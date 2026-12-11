"""Etapa 10 (Lab 2): mapas de ocupación y espaciamiento local respecto de los K vecinos."""

from analisis.espacial import MapaOcupacion
from analisis.vecinos import CalculadorEspaciamiento
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class AnalisisEspacialCientifico(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    @property
    def nombre(self) -> str:
        return "[Lab 2] Mapas de ocupación y espaciamiento local"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        obs = resultado.tablas["observaciones"]
        tramos = resultado.tablas["tramos"]

        mapa = MapaOcupacion(contexto.tamano_celda_m, contexto.limites_x_mapa, contexto.limites_y_mapa)
        mapas = mapa.calcular(obs, tramos)
        resultado.extras["mapas"] = mapas
        resultado.tablas["mapa_ocupacion"] = mapa.a_tabla(mapas)
        resultado.tablas["mapa_resumen"] = mapa.resumen_zonas(mapas)

        calc = CalculadorEspaciamiento(contexto.k_vecinos, contexto.paso_frames_modelo, contexto.x_region_modelo)
        pares, reporte = calc.calcular(obs, obs["v_centrada_m_s"].to_numpy())
        resultado.tablas["pares_espaciamiento_velocidad"] = pares
        resultado.tablas["reporte_espaciamiento"] = reporte
        print(f"  [OK] {len(pares):,}".replace(",", ".") + f" pares (s̄_{contexto.k_vecinos}, v) para el modelado")
        return resultado