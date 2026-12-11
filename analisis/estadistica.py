
"""Estadística descriptiva, valores atípicos y suavizado por media móvil (secciones 5.4, 5.5 y 5.6)."""

import numpy as np
import pandas as pd


class EstadisticaVelocidades:
    """Indicadores descriptivos de una variable de velocidad, agrupados por experimento."""

    @staticmethod
    def descriptivos(valores: pd.Series) -> pd.Series:
        v = valores.dropna().to_numpy()
        if v.size == 0:
            return pd.Series(dtype=float)
        q1, q3 = np.percentile(v, [25, 75])
        return pd.Series({
            "n": int(v.size),
            "media": v.mean(),
            "mediana": np.median(v),
            "minimo": v.min(),
            "maximo": v.max(),
            # Varianza y desviación muestrales (ddof=1): los datos son una muestra del fenómeno
            "varianza": v.var(ddof=1) if v.size > 1 else np.nan,
            "desv_estandar": v.std(ddof=1) if v.size > 1 else np.nan,
            "q1": q1,
            "q3": q3,
            "iqr": q3 - q1,
            "p10": np.percentile(v, 10),
            "p90": np.percentile(v, 90),
            "coef_variacion": v.std(ddof=1) / v.mean() if v.size > 1 and v.mean() > 0 else np.nan,
        })

    def por_experimento(self, tabla: pd.DataFrame, columna: str, unidad: str) -> pd.DataFrame:
        """unidad describe QUÉ se promedia: tramos instantáneos o un valor por peatón."""
        res = (tabla.groupby("experimento", observed=True)[columna]
               .apply(self.descriptivos).unstack())
        res.insert(0, "unidad_de_analisis", unidad)
        return res.reset_index()


class DetectorAtipicos:
    """Criterio del rango intercuartílico, aplicado dentro de cada experimento.

    Un valor es potencialmente atípico si v < Q1 - k·IQR o v > Q3 + k·IQR.
    No se elimina nada: se clasifica para analizar su origen. Si el valor deja de ser
    atípico al suavizar la señal (1 s), es una oscilación breve (balanceo o ruido de
    seguimiento); si sigue siéndolo, es un comportamiento sostenido del peatón.
    """

    def __init__(self, factor: float = 1.5):
        self.factor = factor

    def marcar(self, tramos: pd.DataFrame, col: str = "v_m_s", col_suave: str = "v_suavizada_m_s") -> pd.DataFrame:
        g = tramos.groupby("experimento", observed=True)[col]
        q1 = g.transform(lambda s: s.quantile(0.25))
        q3 = g.transform(lambda s: s.quantile(0.75))
        iqr = q3 - q1
        inf, sup = q1 - self.factor * iqr, q3 + self.factor * iqr

        bajo = tramos[col] < inf
        alto = tramos[col] > sup
        suave = tramos[col_suave]
        suave_fuera = (suave < inf) | (suave > sup)

        tipo = np.select([~(bajo | alto), suave.isna(), suave_fuera],
                         ["normal", "sin_suavizado", "sostenido"], default="transitorio")
        out = tramos.assign(limite_inf=inf, limite_sup=sup,
                            atipico=np.where(bajo, "bajo", np.where(alto, "alto", "")),
                            tipo_atipico=tipo)
        return out

    @staticmethod
    def resumen(marcados: pd.DataFrame) -> pd.DataFrame:
        filas = []
        for nombre, g in marcados.groupby("experimento", observed=True):
            n = len(g)
            at = g[g["atipico"] != ""]
            filas.append({
                "experimento": nombre,
                "limite_inf_m_s": float(g["limite_inf"].iloc[0]),
                "limite_sup_m_s": float(g["limite_sup"].iloc[0]),
                "n_tramos": n,
                "n_atipicos": len(at),
                "pct_atipicos": 100 * len(at) / n if n else np.nan,
                "n_bajos": int((at["atipico"] == "bajo").sum()),
                "n_altos": int((at["atipico"] == "alto").sum()),
                "pct_transitorios": 100 * (at["tipo_atipico"] == "transitorio").mean() if len(at) else np.nan,
                "pct_sostenidos": 100 * (at["tipo_atipico"] == "sostenido").mean() if len(at) else np.nan,
                "peatones_con_atipicos": int(at["id"].nunique()),
                "v_max_atipica_m_s": float(at["v_m_s"].max()) if len(at) else np.nan,
            })
        return pd.DataFrame(filas)


class SuavizadorMediaMovil:
    """Media móvil hacia atrás: v̄_i = (1/k) Σ_{j=0}^{k-1} v_{i-j}.

    Se calcula con sumas acumuladas de NumPy y se reinicia en cada trayectoria, así nunca se
    promedian tramos de dos peatones o de dos experimentos distintos. Los primeros k-1 tramos
    de cada peatón quedan en NaN porque la ventana todavía no está completa.
    """

    @staticmethod
    def suavizar(tramos: pd.DataFrame, k: int, col: str = "v_m_s") -> np.ndarray:
        v = tramos[col].to_numpy(dtype=float)
        n = v.size
        if k <= 1:
            return v.copy()
        exp = tramos["experimento"].cat.codes.to_numpy()
        ids = tramos["id"].to_numpy()
        nueva = np.ones(n, dtype=bool)
        nueva[1:] = (exp[1:] != exp[:-1]) | (ids[1:] != ids[:-1])
        inicio_grupo = np.maximum.accumulate(np.where(nueva, np.arange(n), 0))
        posicion = np.arange(n) - inicio_grupo            # 0, 1, 2... dentro de cada trayectoria

        acumulada = np.concatenate(([0.0], np.cumsum(v)))
        i = np.arange(n)
        suma = acumulada[i + 1] - acumulada[np.maximum(i + 1 - k, 0)]
        media = suma / k
        media[posicion < k - 1] = np.nan
        return media

    def efecto_ventana(self, tramos: pd.DataFrame, ventanas: tuple[int, ...], fps: float) -> pd.DataFrame:
        """Cuánto ruido quita cada ventana y cuánto retraso y pérdida de datos introduce."""
        v = tramos["v_m_s"].to_numpy()
        dv_original = np.nanstd(np.diff(v))
        filas = []
        for k in ventanas:
            vs = self.suavizar(tramos, k)
            ok = ~np.isnan(vs)
            filas.append({
                "ventana_frames": k,
                "ventana_s": k / fps,
                "retraso_s": (k - 1) / 2 / fps,
                "pct_tramos_sin_valor": 100 * (~ok).mean(),
                "desv_original_m_s": float(np.std(v[ok])),
                "desv_suavizada_m_s": float(np.std(vs[ok])),
                "ruido_eliminado_m_s": float(np.std(v[ok] - vs[ok])),
                "rugosidad_relativa": float(np.nanstd(np.diff(vs)) / dv_original),
            })
        return pd.DataFrame(filas)


def serie_temporal_experimento(tramos: pd.DataFrame, ancho_s: float = 1.0, k: int = 5) -> pd.DataFrame:
    """Rapidez media del experimento por intervalos de tiempo, original y suavizada (k intervalos)."""
    t = tramos.assign(bin_s=(tramos["t_medio_s"] // ancho_s) * ancho_s)
    serie = (t.groupby(["experimento", "bin_s"], observed=True)
             .agg(v_media_m_s=("v_m_s", "mean"), n_tramos=("v_m_s", "size"), n_peatones=("id", "nunique"))
             .reset_index())
    serie["v_media_suavizada_m_s"] = (serie.groupby("experimento", observed=True)["v_media_m_s"]
                                      .transform(lambda s: s.rolling(k, min_periods=k).mean()))
    return serie
