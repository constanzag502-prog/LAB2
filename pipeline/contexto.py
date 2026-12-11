"""Configuración de una ejecución del pipeline."""

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

# Configuración de la ejecución: todos los parámetros del análisis en un solo lugar 
@dataclass
class ContextoPipeline:
    #  Rutas de entrada y salida, y FPS (None = se lee de la cabecera de cada archivo) 
    ruta_entrada: Path
    ruta_salida: Path
    fps: float | None = None  # None = se lee de "# framerate" en cada archivo

    ##Parámetros de detención: umbral de velocidad y duración mínima 
    umbral_detencion: float = 0.2      # m/s velocidad bajo la cual se considera detenido
    duracion_min_detencion: float = 0.5  # s duración mínima de un episodio

    ## Parámetros de validación: salto imposible, largo y desplazamiento mínimos 
    v_max_salto: float = 4.0           # [m/s] tramo más rápido que esto = error de seguimiento
    min_frames: int = 10               # trayectorias con menos observaciones se descartan
    min_desplazamiento: float = 0.5    # [m] desplazamiento neto mínimo

    #Geometría de medición: ancho del corredor, área de densidad, línea de flujo y zonas 
    ancho_corredor: float = 5.0        # [m] ancho b del pasillo (UNI_CORR_500)
    largo_area: float = 2.0            # [m] largo en x del área de medición de densidad
    x_linea_flujo: float = 0.0         # [m] posición de la línea transversal de flujo
    limites_zonas: tuple[float, ...] = (-4.5, -1.5, 1.5, 4.5)  # [m] bordes de las 3 zonas en x

    #Series temporales: muestreo, ventana estacionaria y ventana de flujo 
    paso_muestreo_frames: int = 5      # [LAB 2] restaurado: cada cuántos frames se evalúa rho(t) y v(t)
    fraccion_estacionario: tuple[float, float] = (0.15, 0.85)  # ventana estacionaria
    ventana_flujo_s: float = 10.0      # [s] ancho de las ventanas de flujo


    #Cambios de régimen durante la corrida---
    # Tiempo [s] en que se separa la corrida en dos tramos.
    # Exp 08: la página corridor5 de Jülich documenta un cambio del ancho de salida
    # "alrededor del minuto 1:30", y en los datos el diagrama N-t muestra una meseta
    # sin cruces desde ~90 s. Las dos tablas de esa página no coinciden en los anchos
    # del 08, por eso el informe debe verificar el detalle en el JSON de metadatos.
    # Exp 09: los tiempos documentados (2:40 y 4:15) quedan fuera de los ~80 s de la
    # grabación central, así que no se declara tramo y se reporta como no estacionario.
    cambios_geometria_s: dict[str, float] = field(
        default_factory=lambda: {"traj_UNI_CORR_500_08": 90.0}
    )

    #CAMBIOS LAB2 
    # Cinemática vectorizada
    ventana_velocidad_centrada_s: float = 1.0   # [s] ventana de la velocidad centrada usada en el modelado
    # Comparación de implementaciones (Lab 1 con bucles vs NumPy)
    repeticiones_benchmark: int = 7
    # Suavizado por media móvil (ventana en frames) y ventanas a comparar
    ventana_suavizado: int = 25                 # 25 frames = 1 s a 25 fps
    ventanas_comparacion: tuple[int, ...] = (5, 25, 50)
    # Valores atípicos por rango intercuartílico
    factor_iqr: float = 1.5
    # Mapas de calor
    tamano_celda_m: float = 0.25
    limites_x_mapa: tuple[float, float] = (-6.0, 5.5)
    limites_y_mapa: tuple[float, float] = (-0.5, 5.5)
    # Espaciamiento local (vecinos más cercanos)
    k_vecinos: int = 10
    paso_frames_modelo: int = 5                 # se evalúa 1 de cada 5 frames (0,2 s) para reducir dependencia
    x_region_modelo: tuple[float, float] = (-3.0, 3.0)  # región central, lejos de entrada y salida
    # Validación de modelos: experimentos reservados (no participan en el ajuste)
    experimentos_validacion: tuple[str, ...] = ("traj_UNI_CORR_500_03", "traj_UNI_CORR_500_06", "traj_UNI_CORR_500_09")
    fraccion_ajuste_temporal: float = 0.7       # validación secundaria por bloques temporales
    # Semilla para submuestreos de gráficos (reproducibilidad)
    semilla: int = 42

    #Convierte la configuración a diccionario para guardarla en el JSON de resultados
    def como_diccionario(self) -> dict[str, Any]:
        """Versión serializable a JSON de toda la configuración."""
        datos = asdict(self)
        datos["ruta_entrada"] = str(self.ruta_entrada)
        datos["ruta_salida"] = str(self.ruta_salida)
        datos["limites_zonas"] = list(self.limites_zonas)
        datos["fraccion_estacionario"] = list(self.fraccion_estacionario)
        # [LAB 2] las tuplas nuevas también se guardan como listas en el JSON
        for clave in ("ventanas_comparacion", "limites_x_mapa", "limites_y_mapa",
                      "x_region_modelo", "experimentos_validacion"):
            datos[clave] = list(getattr(self, clave))
        return datos