"""Etapa 7 (Lab 2): organización de las observaciones en DataFrames y validación de los datos."""

from analisis.tablas import ConstructorTablas, ValidadorDatos
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class OrganizacionDatos(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):
    """Pasa las trayectorias validadas del Lab 1 a una tabla de Pandas y verifica su consistencia."""

    @property
    def nombre(self) -> str:
        return "[Lab 2] Organización y validación de datos"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        obs = ConstructorTablas().construir(resultado.experimentos)
        validacion = ValidadorDatos(min_obs=contexto.min_frames).validar(obs, resultado.experimentos)
        resultado.tablas["observaciones"] = obs
        resultado.tablas["validacion_datos"] = validacion
        print(f"  [OK] {len(obs):,} observaciones válidas de {obs['id'].nunique()} IDs en "
              f"{obs['experimento'].nunique()} experimentos".replace(",", "."))
        libre = validacion[validacion["experimento_mas_libre"]].iloc[0]
        print(f"  [OK] Chequeo de FPS y unidades: rapidez mediana del experimento más libre "
              f"({libre['experimento'][-2:]}) = {libre['v_mediana_1frame_m_s']:.2f} m/s -> {libre['chequeo_fps_unidades']}")
        return resultado
