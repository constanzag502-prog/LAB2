"""Etapa 13 (Lab 2): generación automática de las visualizaciones científicas."""

from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline
from visualizacion.graficos import GraficadorCientifico


class VisualizacionCientifica(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    @property
    def nombre(self) -> str:
        return "[Lab 2] Visualizaciones científicas"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        t = resultado.tablas
        g = GraficadorCientifico(contexto.ruta_salida / "lab2" / "figuras", contexto.semilla)
        exps = list(t["observaciones"]["experimento"].cat.categories)
        muestra = [exps[0], exps[len(exps) // 2], exps[-1]]     # baja, media y alta densidad

        rutas = [
            g.trayectorias(t["observaciones"]),
            g.histograma(t["tramos"], t["por_peaton"]),
            g.cajas(t["tramos"], t["atipicos_resumen"]),
            g.serie_temporal(t["tramos"], t["serie_temporal_experimento"], resultado.extras["suavizados"], muestra),
            *g.mapas_calor(resultado.extras["mapas"]),
            g.espaciamiento_velocidad(t["pares_espaciamiento_velocidad"], resultado.extras["ajustes"], contexto.k_vecinos),
            g.residuos(t["pares_espaciamiento_velocidad"], resultado.extras["ajustes"],
                       resultado.extras["residuos_bins"], contexto.k_vecinos),
            g.flujo_densidad(t["flujo_serie_q"], t["flujo_ventanas_q_vs_J"], t["flujo_resumen"]),
        ]
        if "benchmark" in t:
            rutas.append(g.benchmark(t["benchmark"]))
        resultado.extras["figuras"] = rutas
        print(f"  [OK] {len(rutas)} figuras en '{g.carpeta}'")
        return resultado
