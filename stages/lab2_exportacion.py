
"""Etapa 14 (Lab 2): exportación de tablas, datos procesados, configuración y resumen comparativo."""

import json
import platform
from datetime import datetime

import matplotlib
import numpy as np
import pandas as pd
import scipy

from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline

# Tabla -> subcarpeta dentro de results/lab2
DESTINOS = {
    "validacion_datos": "validacion", "consistencia_lab1": "validacion", "benchmark": "validacion",
    "por_peaton": "estadistica", "estadistica_velocidad": "estadistica", "estadistica_aceleracion": "estadistica",
    "atipicos_resumen": "estadistica", "efecto_ventana": "estadistica", "serie_temporal_experimento": "estadistica",
    "mapa_ocupacion": "espacial", "mapa_resumen": "espacial", "reporte_espaciamiento": "espacial",
    "pares_espaciamiento_velocidad": "espacial",
    "modelos_parametros": "modelos", "modelos_metricas": "modelos", "modelos_por_experimento": "modelos",
    "modelos_validacion": "modelos", "modelos_residuos_por_tramo": "modelos", "modelos_predicciones": "modelos",
    "flujo_serie_q": "flujo", "flujo_ventanas_q_vs_J": "flujo", "flujo_resumen": "flujo",
}
# Tablas muy grandes: se guardan comprimidas (pandas las lee igual con read_csv)
COMPRIMIDAS = {"pares_espaciamiento_velocidad", "modelos_predicciones", "mapa_ocupacion"}


class ExportacionLab2(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    def __init__(self, exportar_detalle: bool = True):
        self.exportar_detalle = exportar_detalle

    @property
    def nombre(self) -> str:
        return "[Lab 2] Exportación de resultados"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        base = contexto.ruta_salida / "lab2"
        t = resultado.tablas

        for nombre, carpeta in DESTINOS.items():
            if nombre not in t:
                continue
            destino = base / carpeta
            destino.mkdir(parents=True, exist_ok=True)
            archivo = destino / (f"{nombre}.csv.gz" if nombre in COMPRIMIDAS else f"{nombre}.csv")
            t[nombre].to_csv(archivo, index=False, float_format="%.6g")

        # Datos procesados y validados por experimento: observaciones y tramos con v, a, suavizado y atípicos
        if self.exportar_detalle:
            carpeta = base / "datos_procesados"
            carpeta.mkdir(parents=True, exist_ok=True)
            cols_tr = ["id", "frame_ini", "frame_fin", "t_medio_s", "x_medio", "y_medio", "d_m", "dt_s",
                       "v_m_s", "a_tangencial_m_s2", "v_suavizada_m_s", "atipico", "tipo_atipico"]
            for nombre, g in t["tramos"].groupby("experimento", observed=True):
                g[cols_tr].to_csv(carpeta / f"tramos_{nombre}.csv.gz", index=False, float_format="%.5g")
            for nombre, g in t["observaciones"].groupby("experimento", observed=True):
                g[["id", "frame", "t_s", "x", "y", "v_centrada_m_s"]].to_csv(
                    carpeta / f"observaciones_{nombre}.csv.gz", index=False, float_format="%.5g")

        resumen = self._resumen_comparativo(resultado)
        t["resumen_comparativo"] = resumen
        resumen.to_csv(base / "resumen_comparativo_experimentos.csv", index=False, float_format="%.4f")

        config = {
            "fecha_ejecucion": datetime.now().isoformat(timespec="seconds"),
            "parametros": contexto.como_diccionario(),
            "versiones": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                          "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
            "figuras": [p.name for p in resultado.extras.get("figuras", [])],
        }
        with open(base / "config_lab2.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False, default=str)
        print(f"  [OK] Resultados del Lab 2 en '{base}'")
        return resultado

    @staticmethod
    def _resumen_comparativo(resultado: ResultadoAnalisis) -> pd.DataFrame:
        t = resultado.tablas
        est = t["estadistica_velocidad"]
        inst = est[est["unidad_de_analisis"].str.startswith("tramo suavizado")].set_index("experimento")
        pea = est[est["unidad_de_analisis"].str.startswith("peaton")].set_index("experimento")
        pares = t["pares_espaciamiento_velocidad"].groupby("experimento", observed=True)
        mod = t["modelos_por_experimento"]
        w = mod[mod["modelo"] == "weidmann"].set_index("experimento")
        li = mod[mod["modelo"] == "lineal"].set_index("experimento")
        fl = t["flujo_resumen"].set_index("experimento")
        at = t["atipicos_resumen"].set_index("experimento")

        filas = []
        for e in resultado.experimentos:
            n = e.nombre
            filas.append({
                "experimento": n,
                "peatones": len(e.metricas_individuales),
                "v_media_suav_m_s": inst.at[n, "media"], "v_mediana_suav_m_s": inst.at[n, "mediana"],
                "v_iqr_suav_m_s": inst.at[n, "iqr"], "v_p10_m_s": inst.at[n, "p10"], "v_p90_m_s": inst.at[n, "p90"],
                "v_media_por_peaton_m_s": pea.at[n, "media"],
                "pct_tramos_atipicos": at.at[n, "pct_atipicos"],
                "s10_mediana_m": pares.get_group(n)["s_k_m"].median() if n in pares.groups else np.nan,
                "rho_estacionaria_1_m2": fl.at[n, "rho_media_1_m2"] if n in fl.index else np.nan,
                "J_1_s": fl.at[n, "J_medio_1_s"] if n in fl.index else np.nan,
                "J_por_ancho_1_m_s": fl.at[n, "J_por_ancho_1_m_s"] if n in fl.index else np.nan,
                "q_rho_v_1_m_s": fl.at[n, "q_rho_v_1_m_s"] if n in fl.index else np.nan,
                "RMSE_lineal_exp_m_s": li.at[n, "RMSE"] if n in li.index else np.nan,
                "RMSE_weidmann_exp_m_s": w.at[n, "RMSE"] if n in w.index else np.nan,
            })
        return pd.DataFrame(filas)