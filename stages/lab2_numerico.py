"""Etapa 8 (Lab 2): cinemática vectorizada, consistencia con el Lab 1 y comparación de rendimiento."""

import pandas as pd

from analisis.benchmark import ComparadorImplementaciones
from analisis.cinematica import CinematicaVectorizada
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class ProcesamientoNumerico(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    def __init__(self, ejecutar_benchmark: bool = True):
        self.ejecutar_benchmark = ejecutar_benchmark

    @property
    def nombre(self) -> str:
        return "[Lab 2] Procesamiento numérico vectorizado"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        obs = resultado.tablas["observaciones"]
        cin = CinematicaVectorizada()

        tramos = cin.calcular_tramos(obs)
        tramos["a_tangencial_m_s2"] = cin.calcular_aceleracion(tramos)
        obs["v_centrada_m_s"] = cin.velocidad_centrada(obs, contexto.ventana_velocidad_centrada_s)
        por_peaton = cin.metricas_por_peaton(obs, tramos)

        # Consistencia con los indicadores individuales del Lab 1 (redondeados a 4 decimales allá)
        lab1 = pd.concat([pd.DataFrame(e.metricas_individuales).assign(experimento=e.nombre)
                          for e in resultado.experimentos], ignore_index=True)
        unido = por_peaton.merge(lab1, on=["experimento", "id"], suffixes=("_lab2", "_lab1"))
        consistencia = []
        for col in ("T_s", "Dr_m", "D_m", "v_media_m_s", "E"):
            dif = (unido[f"{col}_lab2"] - unido[f"{col}_lab1"]).abs()
            consistencia.append({"indicador": col, "peatones_comparados": len(unido),
                                 "diferencia_max": float(dif.max()), "diferencia_media": float(dif.mean()),
                                 "tolerancia": 1e-4, "consistente": bool(dif.max() <= 1e-4)})
        consistencia = pd.DataFrame(consistencia)

        resultado.tablas["tramos"] = tramos
        resultado.tablas["por_peaton"] = por_peaton
        resultado.tablas["consistencia_lab1"] = consistencia
        print(f"  [OK] {len(tramos):,} tramos; consistencia con Lab 1: "
              f"{'sí' if consistencia['consistente'].all() else 'NO'}".replace(",", "."))

        if self.ejecutar_benchmark:
            # Experimentos de tamaño pequeño, medio y grande para ver cómo escala
            por_tamano = sorted(resultado.experimentos, key=lambda e: sum(len(t.observaciones) for t in e.trayectorias))
            elegidos = [por_tamano[0], por_tamano[len(por_tamano) // 2], por_tamano[-1]]
            bench = ComparadorImplementaciones(contexto.repeticiones_benchmark).comparar(elegidos, obs)
            resultado.tablas["benchmark"] = bench
            for _, f in bench.iterrows():
                print(f"  [Benchmark] {f['experimento'][-2:]}: Lab 1 {f['t_lab1_mediana_s']:.3f} s, "
                      f"NumPy {f['t_numpy_mediana_s']:.4f} s ({f['aceleracion_x']:.0f}x)")
        return resultado
