"""Etapa 12 (Lab 2): densidad, velocidad y flujo (q = ρ·v frente a J = N/Δt)."""

from analisis.flujo import AnalisisFlujoDensidad
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class FlujoDensidad(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    @property
    def nombre(self) -> str:
        return "[Lab 2] Flujo y densidad peatonal"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        analisis = AnalisisFlujoDensidad(contexto.ancho_corredor, contexto.ventana_flujo_s)
        serie = analisis.serie_instantanea(resultado.experimentos)
        ventanas = analisis.por_ventanas(resultado.experimentos, serie)
        resumen = analisis.resumen(ventanas, resultado.experimentos)
        resultado.tablas["flujo_serie_q"] = serie
        resultado.tablas["flujo_ventanas_q_vs_J"] = ventanas
        resultado.tablas["flujo_resumen"] = resumen
        print(f"  [OK] q = ρ·v comparado con J/b en {len(resumen)} experimentos")
        return resultado