# Análisis de Dinámica Peatonal - Laboratorios 1 y 2

**Integrantes:** Constanza Guerrero, Maura Lopez, Vicente Pinto, George Jauregui

**Descripción:**
Pipeline modular automatizado en Python para el procesamiento y análisis de los 9 experimentos de trayectorias peatonales en un corredor unidireccional.

**Laboratorio 2.** El pipeline del Lab 1 se mantiene y se extiende con 8 etapas nuevas que usan NumPy, Pandas, Matplotlib y SciPy: organización y validación de los datos en DataFrames, cinemática vectorizada (rapidez y variación temporal de la rapidez) con comparación de rendimiento frente al Lab 1, estadística descriptiva, valores atípicos por IQR y suavizado por media móvil, mapas de calor, espaciamiento local respecto de los 10 vecinos más cercanos, ajuste y validación de los modelos lineal y de Weidmann, análisis de flujo y densidad ($q = \rho v$ frente a $J$), y 9 visualizaciones generadas automáticamente. Ver la sección **8. Laboratorio 2** y `decisiones.md`.

**Laboratorio 1.** El sistema ejecuta 6 etapas secuenciales (Carga, Preparación, Análisis Individual, Análisis Espacial, Comparación Colectiva y Exportación) para calcular métricas cinemáticas, episodios de detención, perfiles por zona según sentido de avance, densidad en estado estacionario, flujo con interpolación lineal y el diagrama fundamental.


---


## 1. Requisitos
- **Sistema Operativo:** Linux (Servidor remoto de la universidad, Ubuntu nativo o WSL).
- **Versión de Python:** Python 3.11 o superior (las versiones fijadas de `pandas` 3.x y `numpy` 2.x no instalan en 3.10). Verificar en el servidor con `python3 --version`.
- **Dependencias:** `pandas`, `numpy`, `matplotlib` y `scipy` (especificadas en `requirements.txt`).

## 2. Instalación y Configuración desde Cero (Primera vez en WSL)

Si es la primera vez que utilizas WSL en tu computador, sigue este procedimiento detallado para preparar el entorno de trabajo:

### Instalar WSL en Windows (si aún no lo tienes)
1. Abre el menú de inicio de Windows, busca **PowerShell**, haz clic derecho sobre él y selecciona **"Ejecutar como administrador"**.
2. Ejecuta el comando de instalación:

       wsl --install

3. Dentro de WSL, actualiza el sistema e instala git y Python:

       sudo apt update && sudo apt upgrade -y
       sudo apt install git -y
       sudo apt install python3 python3-pip python3-venv -y

### Clonar el Repositorio e Instalar Dependencias

    git clone https://github.com/constanzag502-prog/lab2.git
    cd lab2
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python3 main.py --input ./data --output ./results


## 3. Formato y Ubicación de los Datos
Los 9 archivos de entrada (`traj_UNI_CORR_500_01.txt` al `traj_UNI_CORR_500_09.txt`) deben ubicarse dentro de la carpeta `./data/` en la raíz del proyecto.
- **Formato esperado:** Archivos de texto plano (`.txt`) con cabeceras comentadas con `#` (incluyendo `# framerate: 25.00`) y 5 columnas separadas por espacios en blanco: `id`, `frame`, `x`, `y`, `z`, con coordenadas expresadas en metros (`[m]`).


## 4. Ejecución
El programa se ejecuta siempre desde la raíz del repositorio en modo *headless* (backend `Agg`, sin requerir pantalla gráfica):


    python3 main.py --input ./data --output ./results


Con todos los parámetros explícitos (equivale a los valores por defecto):


    python3 main.py --input ./data --output ./results --umbral-detencion 0.2 --duracion-detencion 0.5 --v-max-salto 4.0 --largo-area 2.0


Tiempo de ejecución de referencia para los 9 experimentos: ~30 s las etapas del Lab 1 y ~1 min 40 s el pipeline completo (Lab 1 + Lab 2). Con `--sin-detalle` baja a ~45 s.


**Descripción de argumentos y valores por defecto:**
- `--input`: Ruta al archivo o directorio con los archivos `.txt` de entrada (por defecto: `./data`).
- `--output`: Ruta al directorio donde se exportarán las tablas CSV, el JSON y las figuras PNG (por defecto: `./results`).
- `--fps`: Frecuencia de muestreo en cuadros por segundo. Por defecto es `None` (se extrae automáticamente de `# framerate:` en la cabecera de cada archivo; si se indica por consola, sobrescribe dicho valor).
- `--umbral-detencion`: Velocidad en `[m/s]` bajo la cual un tramo se considera detenido (por defecto: `0.2`).
- `--duracion-detencion`: Duración mínima en `[s]` para contar un episodio de detención (por defecto: `0.5`).
- `--v-max-salto`: Velocidad en `[m/s]` sobre la cual un tramo se considera error de seguimiento. Esos puntos se eliminan uno a uno sin descartar al peatón (por defecto: `4.0`).
- `--largo-area`: Largo en `[m]` del área de medición de densidad, centrada en `x = 0` y con todo el ancho del corredor (por defecto: `2.0`). Se acepta también `--ancho-zona` como alias.


Los demás parámetros metodológicos (ancho del corredor, límites de las zonas, posición de la línea de flujo, ventana estacionaria, muestreo, tramos del exp 08) están definidos en un solo lugar, `pipeline/contexto.py`, y se registran completos en `results/config_y_validacion.json` en cada ejecución.


*Para consultar la ayuda en consola:* `python3 main.py --help`


## 5. Salidas Generadas
Al finalizar la ejecución, el pipeline crea automáticamente en `--output` (`./results/`) la siguiente estructura de archivos con unidades explícitas en las columnas:


- `results/<experimento>/individuales.csv`: Una fila por peatón válido con `id`, `x0_m`, `y0_m`, `xf_m`, `yf_m`, `T_s`, `Dr_m`, `D_m`, `v_media_m_s`, `v_max_1frame_m_s`, `v_max_1s_m_s`, `E`, `n_detenciones`, `t_detenido_s`, `pct_detenido`.
- `results/<experimento>/zonas.csv`: Métricas por zona según sentido de avance (`Zona Entrada`, `Zona Central`, `Zona Salida`) con `n_peatones`, `v_media_m_s`, `v_std_m_s` y `t_medio_s`.
- `results/<experimento>/densidad.csv`: Serie temporal cada 5 frames con `frame`, `t_s`, `N`, `rho_1_m2`, `v_media_area_m_s`, indicador booleano `estado_estacionario` (15% a 85% de la duración) y `tramo` (1 o 2, solo distinto de 1 en experimentos con cambio de régimen declarado).
- `results/<experimento>/flujo.csv`: Registro de cruces en `x = 0 [m]` con interpolación lineal (`id`, `frame_cruce`, `t_cruce_s`).
- `results/<experimento>/flujo_ventanas.csv`: Flujo peatonal `J_ventana_1_s` calculado en ventanas de `10 [s]`.
- `results/resumen_experimentos.csv`: Tabla comparativa de los 9 experimentos ordenada de menor a mayor densidad media. Incluye la validación hidrodinámica (`flujo_hidrodinamico_1_s` y `diferencia_J_pct`), el control de estacionariedad (`variacion_rho_ventana_pct`, `estacionario_confiable`) y, para el exp 08, densidad, velocidad y flujo antes y después del cambio de régimen (`*_tramo1_*`, `*_tramo2_*`).
- `results/config_y_validacion.json`: Todos los parámetros usados en la ejecución y, por experimento, observaciones leídas y descartadas por regla, puntos eliminados por salto, y trayectorias descartadas por cortas o por saltos irrecuperables.
- `results/figuras/*.png`: Figuras de alta resolución para el informe:
  1. `trayectorias_<experimento>.png` (para cada uno de los 9 experimentos).
  2. `histograma_velocidades.png` (justificación del umbral de detención).
  3. `boxplot_velocidad_eficiencia.png` (comparación individual de los 9 experimentos).
  4. `velocidad_por_zona.png` (barras con dispersión por zona de avance).
  5. `densidad_tiempo_todos.png` (series de tiempo marcando el estado estacionario).
  6. `diagrama_fundamental.png` (velocidad vs densidad en el área para los 9 experimentos).
  7. `diagrama_nt_todos.png` (curvas escalonadas N-t de los 9 experimentos).


## 6. Exploración (opcional)
`exploracion.ipynb` contiene la exploración inicial, el autochequeo de los cálculos y la prueba del caso borde de detenciones. Se ejecuta desde la raíz del repositorio y guarda todo en `results/exploracion/`. No es necesario para correr el pipeline.


## 7. Estructura del Repositorio


    lab2/
    ├── data/                       # Archivos .txt de entrada de los 9 experimentos
    ├── models/                     # Entidades de datos y geometría del dominio
    │   ├── __init__.py             # Exportación de modelos
    │   ├── observacion.py          # Dataclass inmutable (frozen=True) de cada registro (frame, x, y, z)
    │   ├── trayectoria.py          # Trayectoria individual, velocidades con map/reduce, limpieza de saltos y detenciones
    │   ├── experimento.py          # Contenedor del experimento, sentido de avance y vista por frame
    │   ├── area_medicion.py        # Polígono rectangular para cálculo de densidad y velocidad espacial
    │   ├── linea_medicion.py       # Línea transversal para detección de cruces e interpolación de flujo
    │   ├── metricas.py             # Funciones matemáticas puras (distancia euclidiana)
    │   └── resultado_analisis.py   # Contenedor global de resultados de los 9 experimentos
    ├── pipeline/                   # Motor de ejecución secuencial
    │   ├── __init__.py             # Inicializador del paquete pipeline
    │   ├── contexto.py             # TODOS los parámetros de ejecución y metodológicos (ContextoPipeline)
    │   ├── etapa.py                # Clase base abstracta (EtapaPipeline)
    │   └── pipeline.py             # Orquestador de las etapas del pipeline
    ├── analisis/                   # [Lab 2] Lógica científica, sin dependencias del pipeline
    │   ├── tablas.py               # ConstructorTablas y ValidadorDatos (Pandas, sección 4.2)
    │   ├── cinematica.py           # CinematicaVectorizada: d, v, aceleración tangencial y v centrada (NumPy)
    │   ├── benchmark.py            # ComparadorImplementaciones: Lab 1 vs NumPy (tiempo y consistencia)
    │   ├── estadistica.py          # Descriptivos, DetectorAtipicos (IQR) y SuavizadorMediaMovil
    │   ├── espacial.py             # MapaOcupacion con np.histogram2d
    │   ├── vecinos.py              # CalculadorEspaciamiento con scipy.spatial.cKDTree (K = 10)
    │   ├── modelos.py              # ModeloLineal, ModeloWeidmann (Strategy), ajuste, evaluación y validación
    │   └── flujo.py                # AnalisisFlujoDensidad: q = ρ·v frente a J/b
    ├── visualizacion/
    │   └── graficos.py             # [Lab 2] GraficadorCientifico: las 8 visualizaciones exigidas + benchmark
    ├── stages/                     # Etapas modulares de procesamiento
    │   ├── __init__.py             # Exportación de las 14 etapas
    │   ├── carga.py                # Etapa 1: Carga de los 9 archivos .txt
    │   ├── preparacion.py          # Etapa 2: Limpieza de saltos punto a punto y descarte de trayectorias cortas
    │   ├── individual.py           # Etapa 3: Cálculo de indicadores cinemáticos y detenciones
    │   ├── espacial.py             # Etapa 4: Zonas, serie de densidad y cruces de flujo
    │   ├── colectivo.py            # Etapa 5: Resumen comparativo de los 9 experimentos
    │   ├── exportacion.py          # Etapa 6: Escritura de CSV, JSON y generación de figuras PNG
    │   ├── lab2_tablas.py          # Etapa 7: Organización y validación de datos
    │   ├── lab2_numerico.py        # Etapa 8: Cinemática vectorizada, consistencia con Lab 1 y benchmark
    │   ├── lab2_estadistico.py     # Etapa 9: Estadística, atípicos y suavizado
    │   ├── lab2_espacial.py        # Etapa 10: Mapas de calor y espaciamiento local
    │   ├── lab2_modelado.py        # Etapa 11: Modelos lineal y de Weidmann (curve_fit)
    │   ├── lab2_flujo.py           # Etapa 12: Flujo y densidad
    │   ├── lab2_visualizacion.py   # Etapa 13: Figuras del Lab 2
    │   └── lab2_exportacion.py     # Etapa 14: CSV, datos procesados, config y resumen comparativo
    ├── results/                    # Carpeta de salida generada automáticamente por main.py
    ├── cargador.py                 # Lector de cabeceras (# framerate) e ingesta con Pandas
    ├── validacion.py               # Predicados de validación espacial con filter()
    ├── main.py                     # Punto de entrada CLI con argparse y backend Agg
    ├── exploracion.ipynb           # Cuaderno de exploración y pruebas a mano (guarda en results/exploracion/, no pisa el pipeline)
    ├── decisiones.md               # Bitácora de justificación metodológica y de diseño
    ├── requirements.txt            # Lista de librerías requeridas para el entorno virtual
    ├── .gitignore                  # Exclusión de .venv/, __pycache__/, datos procesados pesados y temporales
    └── README.md                   # Documentación principal del proyecto


## 8. Laboratorio 2

### 8.1 Ejecución

El mismo comando del Lab 1 ejecuta ahora las 14 etapas:

    python3 main.py --input ./data --output ./results

Argumentos nuevos (todos opcionales):

- `--k-vecinos`: vecinos más cercanos para el espaciamiento medio $\bar s$ (por defecto: `10`).
- `--ventana-suavizado`: tamaño $k$ en frames de la media móvil (por defecto: `25`, es decir 1 s a 25 fps).
- `--celda-mapa`: tamaño en metros de las celdas del mapa de calor (por defecto: `0.25`).
- `--validacion`: experimentos reservados para evaluar los modelos, sin participar en el ajuste (por defecto: `03,06,09`).
- `--repeticiones`: repeticiones de cada medición de tiempo en la comparación Lab 1 vs NumPy (por defecto: `7`).
- `--sin-benchmark`: omite la comparación de rendimiento.
- `--sin-detalle`: no exporta los datos procesados por observación (la parte más lenta y pesada).
- `--solo-lab1`: ejecuta solo las 6 etapas del Lab 1.

Ejemplo con todo explícito:

    python3 main.py --input ./data --output ./results --k-vecinos 10 --ventana-suavizado 25 --celda-mapa 0.25 --validacion 03,06,09 --repeticiones 7

El resto de los parámetros (ventana de la velocidad centrada, paso de muestreo para el modelado, región central del corredor, factor del IQR, semilla) está en `pipeline/contexto.py` y se guarda completo en `results/lab2/config_lab2.json` junto con las versiones de las bibliotecas.

### 8.2 Salidas del Lab 2 (`results/lab2/`)

| Carpeta / archivo | Contenido |
|---|---|
| `validacion/validacion_datos.csv` | Orden temporal, duplicados, frames faltantes, intervalos $\Delta t$, límites espaciales y chequeo de FPS/unidades por experimento |
| `validacion/consistencia_lab1.csv` | Diferencias entre los indicadores del Lab 1 y los recalculados con Pandas/NumPy |
| `validacion/benchmark.csv` | Tiempos (mediana, mínimo, desviación) del Lab 1 vs NumPy y verificación de resultados idénticos |
| `estadistica/estadistica_velocidad.csv` | Media, mediana, mín, máx, varianza, desviación, Q1, Q3, IQR, P10 y P90 por experimento, con tres unidades de análisis (tramo de 1 frame, tramo suavizado, peatón) |
| `estadistica/estadistica_aceleracion.csv` | Lo mismo para la variación temporal de la rapidez |
| `estadistica/atipicos_resumen.csv` | Límites del IQR, cantidad y tipo de atípicos (transitorios o sostenidos) |
| `estadistica/efecto_ventana.csv` | Efecto del tamaño de ventana de la media móvil (ruido eliminado, retraso, datos perdidos) |
| `estadistica/serie_temporal_experimento.csv` | Rapidez media por segundo de cada experimento, original y suavizada |
| `estadistica/por_peaton.csv` | Indicadores individuales recalculados con `groupby` |
| `espacial/mapa_ocupacion.csv.gz` | Frecuencia acumulada, densidad media y rapidez media por celda |
| `espacial/mapa_resumen.csv` | Celda de mayor ocupación y relación ocupación-velocidad |
| `espacial/pares_espaciamiento_velocidad.csv.gz` | Pares $(\bar s_{10}, v)$ usados en el modelado |
| `espacial/reporte_espaciamiento.csv` | Cuántas observaciones quedan en cada filtro del cálculo de vecinos |
| `modelos/modelos_parametros.csv` | Parámetros, errores estándar e intervalos de confianza al 95 % |
| `modelos/modelos_metricas.csv` | MSE, RMSE, R², MAE y sesgo de cada modelo |
| `modelos/modelos_validacion.csv` | Métricas en experimentos reservados y en bloques temporales |
| `modelos/modelos_por_experimento.csv` | Ajuste de ambos modelos dentro de cada experimento |
| `modelos/modelos_residuos_por_tramo.csv` | Media y dispersión de los residuos por intervalos de $\bar s$ |
| `modelos/modelos_predicciones.csv.gz` | Valor observado, predicción y residuo de cada observación |
| `flujo/flujo_resumen.csv` | $J/b$ frente a $q = \rho v$ por experimento, en estado estacionario |
| `flujo/flujo_ventanas_q_vs_J.csv`, `flujo/flujo_serie_q.csv` | Series por ventana de 10 s e instantáneas |
| `resumen_comparativo_experimentos.csv` | Resumen de los 9 experimentos con los indicadores principales |
| `datos_procesados/` | Observaciones y tramos de cada experimento con $v$, aceleración, suavizado y marca de atípico (no se sube a GitHub por su tamaño, ~100 MB; se regenera al ejecutar) |
| `figuras/` | Las visualizaciones del Lab 2 |

Las tablas `.csv.gz` se leen directamente con `pd.read_csv("archivo.csv.gz")`.

### 8.3 Figuras (`results/lab2/figuras/`)

1. `01_trayectorias.png`, trayectorias espaciales de una muestra de peatones por experimento.
2. `02_histograma_velocidades.png`, distribución de la rapidez instantánea suavizada y de la rapidez media por peatón.
3. `03_boxplot_velocidad_experimentos.png`, diagrama de caja por experimento con el porcentaje de atípicos.
4. `04_serie_temporal_velocidad.png`, señal original frente a medias móviles de 5, 25 y 50 frames, y rapidez media de cada experimento en el tiempo.
5. `05_mapa_calor_densidad.png` (densidad media), `05b_mapa_calor_frecuencia.png` (frecuencia acumulada) y `05c_mapa_velocidad.png` (rapidez por celda).
6. `06_espaciamiento_vs_velocidad.png`, nube $(\bar s_{10}, v)$ con los dos ajustes y medias por deciles en cada experimento.
7. `07_residuos_modelos.png`, residuos frente al espaciamiento para ambos modelos.
8. `08_flujo_densidad.png`, $q = \rho v$ frente a $\rho$, $J/b$ en el tiempo y comparación $J/b$ vs $\rho v$.
9. `09_benchmark_vectorizacion.png`, tiempos del Lab 1 frente a NumPy.

### 8.4 Diseño orientado a objetos

La lógica científica vive en `analisis/` y no depende del pipeline, así se puede probar y reutilizar por separado. Cada etapa de `stages/lab2_*.py` solo coordina: toma el `ResultadoAnalisis`, llama a las clases de `analisis/` y guarda sus tablas en `ResultadoAnalisis.tablas`. Los dos modelos implementan la interfaz común `ModeloVelocidad` (patrón Strategy), por lo que el ajuste, la evaluación y la validación funcionan igual para ambos y agregar un tercer modelo no requiere tocar el resto del código.