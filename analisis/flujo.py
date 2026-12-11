"""Relación densidad-velocidad-flujo (sección 8)."""

import numpy as np
import pandas as pd

from models.experimento import Experimento


class AnalisisFlujoDensidad:
    """Compara dos mediciones distintas del flujo.

    - Flujo de cruce J = N / Δt [peatones/s]: cuenta quién atraviesa la línea x = x_linea en
      ventanas de tiempo. Se divide por el ancho b para obtener J/b [peatones/(m·s)].
    - Flujo específico q = ρ·v [peatones/(m·s)]: se calcula en cada instante con la densidad
      y la velocidad media del área de medición (2 m de largo alrededor de la línea).
    Solo son comparables si se miden en el mismo lugar y en el mismo intervalo de tiempo, por eso
    q se promedia dentro de las mismas ventanas que J.
    """

    def __init__(self, ancho_corredor: float, ventana_s: float):
        self.b = ancho_corredor
        self.ventana = ventana_s

    def serie_instantanea(self, experimentos: list[Experimento]) -> pd.DataFrame:
        bloques = []
        for exp in experimentos:
            if not exp.serie_densidad:
                continue
            d = pd.DataFrame(exp.serie_densidad)
            d.insert(0, "experimento", exp.nombre)
            d["q_1_m_s"] = d["rho_1_m2"] * d["v_media_area_m_s"]
            bloques.append(d)
        return pd.concat(bloques, ignore_index=True)

    def por_ventanas(self, experimentos: list[Experimento], serie: pd.DataFrame) -> pd.DataFrame:
        bloques = []
        for exp in experimentos:
            if not exp.flujo_ventanas:
                continue
            j = pd.DataFrame(exp.flujo_ventanas)
            s = serie[serie["experimento"] == exp.nombre]
            ventana = np.floor(s["t_s"] / self.ventana) * self.ventana
            agg = (s.assign(t_ini_s=ventana.round(1))
                   .groupby("t_ini_s")
                   .agg(rho_media_1_m2=("rho_1_m2", "mean"),
                        v_media_m_s=("v_media_area_m_s", lambda x: x[x > 0].mean()),
                        q_media_1_m_s=("q_1_m_s", "mean"),
                        estacionario=("estado_estacionario", "mean"))
                   .reset_index())
            j = j.merge(agg, on="t_ini_s", how="left")
            j.insert(0, "experimento", exp.nombre)
            j["J_por_ancho_1_m_s"] = j["J_ventana_1_s"] / self.b
            j["q_rho_v_media_1_m_s"] = j["rho_media_1_m2"] * j["v_media_m_s"]
            bloques.append(j)
        return pd.concat(bloques, ignore_index=True)

    def resumen(self, ventanas: pd.DataFrame, experimentos: list[Experimento]) -> pd.DataFrame:
        # Solo ventanas completas con cruces y dentro del estado estacionario del Lab 1
        validas = ventanas[(ventanas["n_cruces"] > 0) & (ventanas["estacionario"] >= 0.5)]
        filas = []
        for exp in experimentos:
            w = validas[validas["experimento"] == exp.nombre]
            if w.empty:
                continue
            jb = w["J_por_ancho_1_m_s"].mean()
            q = w["q_media_1_m_s"].mean()
            filas.append({
                "experimento": exp.nombre,
                "ventanas_estacionarias": len(w),
                "rho_media_1_m2": w["rho_media_1_m2"].mean(),
                "v_media_m_s": w["v_media_m_s"].mean(),
                "J_medio_1_s": w["J_ventana_1_s"].mean(),
                "J_por_ancho_1_m_s": jb,
                "q_rho_v_1_m_s": q,
                "diferencia_pct": 100 * abs(q - jb) / jb if jb > 0 else np.nan,
                "J_desv_entre_ventanas_1_s": w["J_ventana_1_s"].std(ddof=1),
            })
        return pd.DataFrame(filas)
