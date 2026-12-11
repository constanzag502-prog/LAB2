"""Punto de entrada del pipeline de análisis de trayectorias peatonales."""

# ===== Backend sin pantalla: permite generar gráficos en el servidor Linux =====
import matplotlib
matplotlib.use("Agg")  # el servidor no tiene pantalla, las figuras se guardan como PNG

import argparse
from pathlib import Path
from typing import Sequence
from pipeline.contexto import ContextoPipeline
from pipeline.pipeline import Pipeline
from stages import (
    CargaExperimentos,
    PreparacionTrayectorias,
    AnalisisIndividual,
    AnalisisEspacial,
    ComparacionExperimentos,
    ExportacionResultados,
    OrganizacionDatos,
    ProcesamientoNumerico,
    AnalisisEstadistico,
    AnalisisEspacialCientifico,
    ModeladoMatematico,
    FlujoDensidad,
    VisualizacionCientifica,
    ExportacionLab2,
)

# ===== Lectura de argumentos de terminal (--input, --output, --fps, umbrales) =====
def crear_parser() -> argparse.ArgumentParser:
    """Crea el analizador de argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Pipeline de análisis de trayectorias peatonales (experimentos UNI_CORR_500)."
    )
    parser.add_argument(
        "--input", type=Path, default=Path("./data"),
        help="Archivo o directorio con los .txt de entrada (por defecto: ./data).",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("./results"),
        help="Directorio de salida (por defecto: ./results).",
    )
    parser.add_argument(
        "--fps", type=float, default=None,
        help="Cuadros por segundo. Si se indica, sobrescribe el '# framerate' de cada archivo.",
    )
    parser.add_argument(
        "--umbral-detencion", type=float, default=0.2,
        help="Velocidad [m/s] bajo la cual un tramo se considera detenido (por defecto: 0.2).",
    )
    parser.add_argument(
        "--duracion-detencion", type=float, default=0.5,
        help="Duración mínima [s] de un episodio de detención (por defecto: 0.5).",
    )
    parser.add_argument(
        "--v-max-salto", type=float, default=4.0,
        help="Velocidad [m/s] sobre la cual un tramo se considera error de seguimiento (por defecto: 4.0).",
    )
    parser.add_argument(
        "--largo-area", "--ancho-zona", dest="largo_area", type=float, default=2.0,
        help="Largo [m] en x del área de medición de densidad, centrada en x=0 (por defecto: 2.0). "
             "'--ancho-zona' se mantiene como alias.",
    )
    # ----- Laboratorio 2 -----
    parser.add_argument(
        "--k-vecinos", type=int, default=10,
        help="Vecinos más cercanos para el espaciamiento medio s̄ (por defecto: 10).",
    )
    parser.add_argument(
        "--ventana-suavizado", type=int, default=25,
        help="Tamaño k [frames] de la media móvil (por defecto: 25 = 1 s a 25 fps).",
    )
    parser.add_argument(
        "--celda-mapa", type=float, default=0.25,
        help="Tamaño [m] de las celdas del mapa de calor (por defecto: 0.25).",
    )
    parser.add_argument(
        "--validacion", type=str, default="03,06,09",
        help="Experimentos reservados para validar los modelos, separados por coma (por defecto: 03,06,09).",
    )
    parser.add_argument(
        "--repeticiones", type=int, default=7,
        help="Repeticiones de cada medición de tiempo en la comparación Lab 1 vs NumPy (por defecto: 7).",
    )
    parser.add_argument(
        "--sin-benchmark", action="store_true",
        help="Omite la comparación de rendimiento (ejecución más rápida).",
    )
    parser.add_argument(
        "--sin-detalle", action="store_true",
        help="No exporta los datos procesados por observación (archivos más pesados).",
    )
    parser.add_argument(
        "--solo-lab1", action="store_true",
        help="Ejecuta solo las 6 etapas del Laboratorio 1.",
    )
    return parser

# ===== Función principal: arma la configuración, define las etapas y ejecuta el pipeline =====
def main(argumentos: Sequence[str] | None = None) -> int:
    """Configura y ejecuta las 6 etapas del Lab 1 y las 8 etapas del Lab 2."""
    configuracion = crear_parser().parse_args(argumentos)
    configuracion.output.mkdir(parents=True, exist_ok=True)

    contexto = ContextoPipeline(
        ruta_entrada=configuracion.input,
        ruta_salida=configuracion.output,
        fps=configuracion.fps,
        umbral_detencion=configuracion.umbral_detencion,
        duracion_min_detencion=configuracion.duracion_detencion,
        v_max_salto=configuracion.v_max_salto,
        largo_area=configuracion.largo_area,
        k_vecinos=configuracion.k_vecinos,
        ventana_suavizado=configuracion.ventana_suavizado,
        tamano_celda_m=configuracion.celda_mapa,
        experimentos_validacion=tuple(
            f"traj_UNI_CORR_500_{e.strip().zfill(2)}" if len(e.strip()) <= 2 else e.strip()
            for e in configuracion.validacion.split(",") if e.strip()
        ),
        repeticiones_benchmark=configuracion.repeticiones,
    )

    etapas = [
        CargaExperimentos(),
        PreparacionTrayectorias(),
        AnalisisIndividual(),
        AnalisisEspacial(),
        ComparacionExperimentos(),
        ExportacionResultados(),
    ]
    if not configuracion.solo_lab1:
        etapas += [
            OrganizacionDatos(),
            ProcesamientoNumerico(ejecutar_benchmark=not configuracion.sin_benchmark),
            AnalisisEstadistico(),
            AnalisisEspacialCientifico(),
            ModeladoMatematico(),
            FlujoDensidad(),
            VisualizacionCientifica(),
            ExportacionLab2(exportar_detalle=not configuracion.sin_detalle),
        ]
    pipeline = Pipeline(etapas)

    print("Configuración seleccionada:")
    print(f"  Entrada: {contexto.ruta_entrada}")
    print(f"  Salida: {contexto.ruta_salida}")
    frecuencia = str(contexto.fps) if contexto.fps is not None else "leída de cabecera (# framerate)"
    print(f"  Frecuencia (fps): {frecuencia}")
    print(f"  Detención: v < {contexto.umbral_detencion} m/s durante >= {contexto.duracion_min_detencion} s")
    print(f"  Salto imposible: v > {contexto.v_max_salto} m/s")
    print(f"  Largo del área de medición: {contexto.largo_area} m")
    if not configuracion.solo_lab1:
        print(f"  [Lab 2] K vecinos: {contexto.k_vecinos} | media móvil: {contexto.ventana_suavizado} frames | "
              f"celda mapa: {contexto.tamano_celda_m} m")
        print(f"  [Lab 2] Experimentos reservados para validar: {', '.join(contexto.experimentos_validacion)}")

    return 0 if pipeline.ejecutar(contexto) else 1

# ===== Ejecución del programa al correr "python3 main.py" =====
if __name__ == "__main__":
    raise SystemExit(main())