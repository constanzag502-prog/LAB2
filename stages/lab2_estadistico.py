
"""Etapa 9 (Lab 2): estadística descriptiva, valores atípicos y suavizado temporal."""

import pandas as pd

from analisis.estadistica import (DetectorAtipicos, EstadisticaVelocidades,
                                  SuavizadorMediaMovil, serie_temporal_experimento)
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class AnalisisEstadistico(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    @property
    def nombre(self) -> str:
        return "[Lab 2] Análisis estadístico y temporal"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        tramos = resultado.tablas["tramos"]
        por_peaton = resultado.tablas["por_peaton"]
        fps = float(resultado.tablas["observaciones"]["fps"].median())

        # Suavizado: la ventana principal y las de comparación
        suav = SuavizadorMediaMovil()
        tramos["v_suavizada_m_s"] = suav.suavizar(tramos, contexto.ventana_suavizado)
        resultado.extras["suavizados"] = {k: suav.suavizar(tramos, k) for k in contexto.ventanas_comparacion}
        resultado.tablas["efecto_ventana"] = suav.efecto_ventana(tramos, contexto.ventanas_comparacion, fps)
        resultado.tablas["serie_temporal_experimento"] = serie_temporal_experimento(tramos)

        # Estadística descriptiva con tres unidades de análisis distintas
        est = EstadisticaVelocidades()
        resultado.tablas["estadistica_velocidad"] = pd.concat([
            est.por_experimento(tramos, "v_m_s", "tramo instantaneo (1 frame)"),
            est.por_experimento(tramos, "v_suavizada_m_s", "tramo suavizado (media movil)"),
            est.por_experimento(por_peaton, "v_media_m_s", "peaton (velocidad media de cada persona)"),
        ], ignore_index=True)
        resultado.tablas["estadistica_aceleracion"] = est.por_experimento(
            tramos, "a_tangencial_m_s2", "tramo instantaneo (1 frame)")

        # Valores atípicos por IQR (se marcan, no se eliminan)
        det = DetectorAtipicos(contexto.factor_iqr)
        marcados = det.marcar(tramos)
        tramos["atipico"] = marcados["atipico"].to_numpy()
        tramos["tipo_atipico"] = marcados["tipo_atipico"].to_numpy()
        resultado.tablas["atipicos_resumen"] = det.resumen(marcados)
        print(f"  [OK] Atípicos (IQR): {100 * (tramos['atipico'] != '').mean():.2f} % de los tramos, "
              f"ninguno eliminado")
        return resultado
