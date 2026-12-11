"""Modelos espaciamiento-velocidad ajustados con scipy.optimize.curve_fit (secciones 7.2 a 7.7).

Se usa el patrón Strategy: ModeloVelocidad define la interfaz común (función, parámetros
iniciales, restricciones) y cada modelo concreto la implementa. El ajuste, la evaluación y la
validación funcionan igual para cualquier modelo.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


class ModeloVelocidad(ABC):
    nombre: str = ""
    parametros: tuple[str, ...] = ()

    @staticmethod
    @abstractmethod
    def funcion(s, *p):
        """v(s̄) para los parámetros p."""

    @abstractmethod
    def valores_iniciales(self, s: np.ndarray, v: np.ndarray) -> list[float]:
        ...

    def restricciones(self):
        return (-np.inf, np.inf)


class ModeloLineal(ModeloVelocidad):
    """v(s̄) = a + b·s̄. a: intercepto [m/s], b: pendiente [1/s]."""
    nombre = "lineal"
    parametros = ("a", "b")

    @staticmethod
    def funcion(s, a, b):
        return a + b * s

    def valores_iniciales(self, s, v):
        b, a = np.polyfit(s, v, 1)       # punto de partida razonable; curve_fit hace el ajuste final
        return [a, b]


class ModeloWeidmann(ModeloVelocidad):
    """v(s̄) = v0 · (1 - exp((ℓ - s̄) / (v0·T))).

    v0: velocidad deseada [m/s], T: tiempo característico de separación [s],
    ℓ: tamaño característico del peatón [m]. Para s̄ → ∞ la velocidad tiende a v0;
    para s̄ = ℓ la velocidad es 0 (bloqueo).
    """
    nombre = "weidmann"
    parametros = ("v0", "T", "l")

    @staticmethod
    def funcion(s, v0, T, l):
        return v0 * (1.0 - np.exp((l - s) / (v0 * T)))

    def valores_iniciales(self, s, v):
        v0 = float(np.percentile(v, 95))          # la velocidad de los más libres
        l = float(max(0.05, 0.8 * np.percentile(s, 1)))
        return [v0, 1.0, l]

    def restricciones(self):
        # Rango físicamente interpretable: v0 entre 0,3 y 3 m/s; T positivo; ℓ entre 0 y 2 m
        return ([0.3, 0.01, 0.0], [3.0, 10.0, 2.0])


@dataclass
class ResultadoAjuste:
    modelo: ModeloVelocidad
    parametros: np.ndarray
    covarianza: np.ndarray
    n: int
    convergio: bool = True
    mensaje: str = ""
    en_limite: list[str] = field(default_factory=list)

    def predecir(self, s):
        return self.modelo.funcion(np.asarray(s, dtype=float), *self.parametros)

    def errores_estandar(self) -> np.ndarray:
        diag = np.diag(self.covarianza) if self.covarianza is not None else np.full(len(self.parametros), np.inf)
        with np.errstate(invalid="ignore"):
            return np.where(np.isfinite(diag) & (diag >= 0), np.sqrt(diag), np.nan)

    def tabla_parametros(self) -> pd.DataFrame:
        se = self.errores_estandar()
        # IC95 solo si el error estándar es finito y el parámetro no quedó pegado a una restricción
        valido = np.isfinite(se) & np.array([p not in self.en_limite for p in self.modelo.parametros])
        return pd.DataFrame({
            "modelo": self.modelo.nombre,
            "parametro": self.modelo.parametros,
            "estimacion": self.parametros,
            "error_estandar": se,
            "ic95_inf": np.where(valido, self.parametros - 1.96 * se, np.nan),
            "ic95_sup": np.where(valido, self.parametros + 1.96 * se, np.nan),
            "en_limite_de_restriccion": [p in self.en_limite for p in self.modelo.parametros],
            "n_observaciones": self.n,
        })


class AjustadorModelos:
    def ajustar(self, modelo: ModeloVelocidad, s: np.ndarray, v: np.ndarray) -> ResultadoAjuste:
        s = np.asarray(s, dtype=float)
        v = np.asarray(v, dtype=float)
        p0 = modelo.valores_iniciales(s, v)
        lim = modelo.restricciones()
        if lim != (-np.inf, np.inf):
            p0 = list(np.clip(p0, np.array(lim[0]) + 1e-6, np.array(lim[1]) - 1e-6))
        try:
            popt, pcov = curve_fit(modelo.funcion, s, v, p0=p0, bounds=lim, maxfev=20000)
            en_limite = []
            if lim != (-np.inf, np.inf):
                inf, sup = np.array(lim[0]), np.array(lim[1])
                for nombre, p, a, b in zip(modelo.parametros, popt, inf, sup):
                    if np.isclose(p, a, atol=1e-4) or np.isclose(p, b, atol=1e-4):
                        en_limite.append(nombre)
            return ResultadoAjuste(modelo, popt, pcov, len(s), True, "ok", en_limite)
        except (RuntimeError, ValueError) as error:
            return ResultadoAjuste(modelo, np.full(len(modelo.parametros), np.nan),
                                   np.full((len(modelo.parametros),) * 2, np.nan), len(s), False, str(error))


class EvaluadorModelos:
    @staticmethod
    def metricas(v: np.ndarray, v_pred: np.ndarray, varianza_minima: float = 1e-6) -> dict:
        v = np.asarray(v, dtype=float)
        e = v - np.asarray(v_pred, dtype=float)
        mse = float(np.mean(e ** 2))
        ss_tot = float(np.sum((v - v.mean()) ** 2))
        # R² solo tiene sentido si las observaciones varían
        r2 = 1 - float(np.sum(e ** 2)) / ss_tot if v.var() > varianza_minima else float("nan")
        return {"n": int(v.size), "MSE": mse, "RMSE": float(np.sqrt(mse)), "R2": r2,
                "MAE": float(np.mean(np.abs(e))), "sesgo_medio": float(np.mean(e))}

    @staticmethod
    def residuos_por_tramos(s: np.ndarray, e: np.ndarray, n_bins: int = 12) -> pd.DataFrame:
        """Media y dispersión de los residuos por intervalos de s̄: revela patrones sistemáticos."""
        cortes = np.unique(np.quantile(s, np.linspace(0, 1, n_bins + 1)))
        grupo = np.clip(np.searchsorted(cortes, s, side="right") - 1, 0, len(cortes) - 2)
        df = pd.DataFrame({"g": grupo, "s": s, "e": e})
        res = df.groupby("g").agg(s_centro_m=("s", "median"), residuo_medio=("e", "mean"),
                                  residuo_desv=("e", "std"), n=("e", "size")).reset_index(drop=True)
        return res


class ValidadorModelos:
    """Evaluación con datos no usados en el ajuste.

    Principal: experimentos completos reservados (independientes entre sí).
    Secundaria: dentro de cada experimento, primer 70 % del tiempo para ajustar y último 30 %
    para evaluar (bloques temporales). Nunca se separan al azar puntos consecutivos de una
    misma trayectoria, porque son casi iguales y la evaluación saldría artificialmente buena.
    """

    def __init__(self, ajustador: AjustadorModelos, evaluador: EvaluadorModelos):
        self.ajustador = ajustador
        self.evaluador = evaluador

    def por_experimentos(self, pares: pd.DataFrame, modelos: list[ModeloVelocidad],
                         reservados: tuple[str, ...]) -> tuple[pd.DataFrame, dict]:
        prueba = pares["experimento"].isin(reservados)
        filas, ajustes = [], {}
        for m in modelos:
            aj = self.ajustador.ajustar(m, pares.loc[~prueba, "s_k_m"], pares.loc[~prueba, "v_m_s"])
            ajustes[m.nombre] = aj
            for conjunto, mask in (("ajuste", ~prueba), ("evaluacion", prueba)):
                sub = pares[mask]
                met = self.evaluador.metricas(sub["v_m_s"], aj.predecir(sub["s_k_m"]))
                filas.append({"estrategia": "experimentos_reservados", "modelo": m.nombre,
                              "conjunto": conjunto, **met})
            for nombre, sub in pares[prueba].groupby("experimento", observed=True):
                met = self.evaluador.metricas(sub["v_m_s"], aj.predecir(sub["s_k_m"]))
                filas.append({"estrategia": "experimentos_reservados", "modelo": m.nombre,
                              "conjunto": f"evaluacion_{nombre}", **met})
        return pd.DataFrame(filas), ajustes

    def por_bloques_temporales(self, pares: pd.DataFrame, modelos: list[ModeloVelocidad],
                               fraccion: float) -> pd.DataFrame:
        t_corte = pares.groupby("experimento", observed=True)["t_s"].transform(
            lambda t: t.min() + fraccion * (t.max() - t.min()))
        ajuste = pares["t_s"] <= t_corte
        filas = []
        for m in modelos:
            aj = self.ajustador.ajustar(m, pares.loc[ajuste, "s_k_m"], pares.loc[ajuste, "v_m_s"])
            for conjunto, mask in (("ajuste", ajuste), ("evaluacion", ~ajuste)):
                sub = pares[mask]
                met = self.evaluador.metricas(sub["v_m_s"], aj.predecir(sub["s_k_m"]))
                filas.append({"estrategia": f"bloque_temporal_{int(fraccion * 100)}_{100 - int(fraccion * 100)}",
                              "modelo": m.nombre, "conjunto": conjunto, **met})
        return pd.DataFrame(filas)
