
# Laboratorio 2: decisiones metodológicas

## 1. Continuidad con el Lab 1
- **Se extiende, no se reconstruye.** Las 6 etapas del Lab 1 siguen corriendo igual y entregan las trayectorias ya validadas y limpias. Las 8 etapas nuevas (`stages/lab2_*.py`) parten de ese resultado.
- **Corrección de un error del Lab 1.** El último commit del Lab 1 eliminó por accidente el parámetro `paso_muestreo_frames` de `pipeline/contexto.py`, que la etapa 4 necesita, y el pipeline se caía con `AttributeError`. Se restauró con su valor original (5 frames).
- **Consistencia verificada.** Los indicadores individuales del Lab 1 ($T$, $D_r$, $D$, $\bar v$, $E$) se recalcularon con `groupby` y NumPy para los 6.231 peatones válidos. La diferencia máxima es $5 \times 10^{-5}$, que es solo el redondeo a 4 decimales de los CSV del Lab 1 (`validacion/consistencia_lab1.csv`).

## 2. Validación de los datos (sección 4.2)
- **FPS: 25 y no 16.** El enunciado indica 16 fps, pero los 9 archivos declaran `# framerate: 25.00`. Se usa 25 por dos razones: es el metadato de los propios datos, y con 25 fps la rapidez mediana del experimento más libre (exp 01) es $1{,}45\text{ m/s}$, dentro del rango de caminata libre de la literatura ($\approx 1{,}34 \pm 0{,}26\text{ m/s}$). Con 16 fps sería $0{,}93\text{ m/s}$, demasiado lenta para un pasillo casi vacío. Este chequeo queda automatizado en `validacion_datos.csv` (`chequeo_fps_unidades`). Si se quisiera usar otro valor, existe `--fps`.
- **Orden temporal.** Se verificó en el archivo original, antes de ordenar: ningún frame aparece fuera de orden dentro de un peatón (`frames_desordenados_en_archivo = 0`).
- **Duplicados.** No hay pares (peatón, frame) repetidos en ningún experimento.
- **Frames faltantes.** Solo aparecen donde el Lab 1 eliminó puntos con saltos imposibles: 69, 63 y 36 huecos en los exp 07, 08 y 09 (74, 80 y 49 frames). Por eso todos los cálculos usan el $\Delta t$ real entre frames y no suponen $\Delta t$ constante.
- **Sin divisiones por cero.** Todo tramo con $\Delta t \le 0$ se descarta antes de dividir, y los indicadores que no pueden calcularse quedan en `NaN` en vez de en 0 (por ejemplo, $\bar s_{10}$ cuando hay menos de 11 peatones en el frame).

## 3. Cinemática vectorizada (sección 5.2)
- **Diferencias sin mezclar trayectorias.** La tabla se ordena por experimento, peatón y frame, se calcula `np.diff` sobre las columnas completas, y una máscara booleana descarta las diferencias entre filas de peatones o experimentos distintos. No hay ningún bucle sobre peatones.
- **Instante asociado a cada velocidad.** $v_i = d_i / \Delta t_i$ es una velocidad media entre dos instantes, por eso se asocia al instante medio del tramo $t_i + \Delta t_i / 2$ y no a $t_i$. La variación temporal de la rapidez $a_i = (v_{i+1} - v_i)/(t_{i+1} - t_i)$ usa esos instantes medios, lo que también corrige automáticamente los intervalos desiguales.
- **Es aceleración tangencial.** Mide cuánto cambia la rapidez (un escalar), no los cambios de dirección, así que no es la aceleración vectorial completa.

## 4. Comparación de implementaciones (sección 5.3)
- **Qué se compara.** La rapidez de todos los tramos de un experimento: `Trayectoria.velocidades()` del Lab 1 (objetos `Observacion` con `zip`, `map` y `filter`) frente a `rapidez_tramos()` (NumPy). En ambos casos los datos ya están cargados en memoria, así se mide solo el cálculo.
- **Cómo se mide.** 7 repeticiones con `time.perf_counter()` y se reporta la mediana, que no se ve afectada por interrupciones puntuales del sistema operativo, junto con el mínimo y la desviación.
- **Resultado.** NumPy es entre 19 y 22 veces más rápido en experimentos de 25 mil a 550 mil observaciones, y entrega exactamente los mismos valores (diferencia máxima 0). El tiempo de ambas crece de forma lineal con el tamaño, pero la constante de NumPy es mucho menor porque el bucle corre en C y no crea un objeto por punto.
- **Limitaciones de la vectorización.** Necesita tener todo en memoria a la vez (aquí ~2,7 millones de filas), obliga a pensar en máscaras para no cruzar trayectorias, y para operaciones pequeñas la ganancia es poca porque domina el costo fijo de crear los arreglos. Al principio se midió también la creación del DataFrame y la ganancia aparente bajaba a 2-3 veces, lo que muestra que hay que cuidar qué se incluye en la medición.

## 5. Estadística descriptiva (sección 5.4)
- **Tres unidades de análisis.** Se reportan por separado: (1) tramos de 1 frame, (2) tramos suavizados con media móvil de 1 s y (3) una rapidez media por peatón. No son equivalentes. Promediar tramos le da más peso a quien estuvo más tiempo en el corredor, que en los experimentos densos es justamente quien iba más lento. Por eso la media por peatón es mayor que la media por tramo en los experimentos densos (exp 09: $0{,}44$ frente a $0{,}31\text{ m/s}$), y casi igual en los poco densos (exp 01: $1{,}51$ frente a $1{,}47\text{ m/s}$).
- **Varianza muestral** (`ddof=1`), porque cada experimento es una muestra del fenómeno.

## 6. Valores atípicos (sección 5.5)
- Se aplica el criterio $Q_1 - 1{,}5\,IQR$ y $Q_3 + 1{,}5\,IQR$ **dentro de cada experimento**, porque cada uno tiene su propia distribución. Entre 2,9 % y 7,5 % de los tramos quedan marcados.
- **No se elimina ninguno.** Cada atípico se clasifica según si sigue siéndolo después de suavizar la señal a 1 s: si desaparece es **transitorio** (balanceo de la cabeza o ruido de seguimiento a escala de 0,04 s), si persiste es **sostenido** (un peatón que de verdad va más rápido o se detiene).
- **Casi todos son altos.** En los experimentos densos el límite inferior es negativo (exp 08 y 09: $-0{,}22\text{ m/s}$), así que una detención nunca se marca como atípica, lo que es correcto porque detenerse en un atasco es un comportamiento legítimo.

## 7. Suavizado por media móvil (sección 5.6)
- Se implementa la fórmula del enunciado, $\bar v_i = \frac{1}{k}\sum_{j=0}^{k-1} v_{i-j}$, con sumas acumuladas de NumPy que se **reinician en cada trayectoria**, así nunca se promedian tramos de dos peatones o dos experimentos distintos.
- **Efecto de la ventana** (`efecto_ventana.csv`): $k = 5$ (0,2 s) deja 22 % de la rugosidad original; $k = 25$ (1 s), 4,7 %; $k = 50$ (2 s), 2,5 %. A cambio, el retraso crece (0,08, 0,48 y 0,98 s) y se pierden más datos al inicio de cada trayectoria (0,9 %, 5,4 % y 11,1 %). Se eligió $k = 25$ porque elimina el balanceo del paso (~1-2 Hz) sin borrar cambios reales de velocidad.
- **Limitaciones.** Es una media hacia atrás, así que la señal suavizada va **atrasada** respecto de la real, y suaviza también los cambios bruscos legítimos (una frenada se ve más lenta de lo que fue).

## 8. Mapas de calor (sección 6.1)
- Cuadrícula de 0,25 m agregada con `np.histogram2d`. Se distinguen dos magnitudes: la **frecuencia acumulada** (observaciones totales por celda, depende de cuánto duró el registro) y la **densidad media** (frecuencia dividida por el número de frames y el área de la celda, en peatones/m², comparable entre experimentos).
- En los experimentos 08 y 09 el mapa aparece "moteado": la gente queda casi quieta durante el atasco y ocupa siempre las mismas celdas.

## 9. Espaciamiento local (sección 7.1)
- **$K = 10$ vecinos** con `scipy.spatial.cKDTree`, solo entre peatones del **mismo experimento y frame**.
- **Condiciones de borde.** El corredor es cerrado y no periódico, así que se usa distancia euclidiana plana sin conectar peatones a través de los extremos. Solo se analizan peatones en la región central $x \in [-3, 3]\text{ m}$, porque cerca de la entrada o la salida todos los vecinos quedan hacia un lado y $\bar s$ se sobreestima. Los vecinos sí se buscan en todo el corredor.
- **Frames sin vecinos suficientes.** Si hay menos de 11 peatones en el frame, $\bar s_{10}$ no está definido y se deja fuera (afecta sobre todo al exp 01).
- **Emparejamiento temporal.** Para que $\bar s$ y $v$ sean del mismo instante y del mismo peatón, la rapidez se calcula **centrada en el frame** de la observación: $v_i = |p_{i+h} - p_{i-h}| / (t_{i+h} - t_{i-h})$ con una ventana de 1 s ($h = 12$ frames). Así se filtra el balanceo sin introducir retraso.
- **Submuestreo.** Se toma 1 de cada 5 frames (0,2 s): frames contiguos son casi idénticos y solo inflarían el número de puntos sin agregar información. Quedan 340.430 pares.

## 10. Modelos (secciones 7.2 y 7.3)
- **Ajuste con `curve_fit`** sobre los 340.430 pares de los 9 experimentos juntos, porque la relación fundamental solo se ve si se cubre todo el rango de espaciamientos.
- **Valores iniciales de Weidmann.** $v_0$ = percentil 95 de la rapidez (los más libres), $\ell$ = 80 % del espaciamiento mínimo y $T = 1\text{ s}$.
- **Restricciones de Weidmann.** $v_0 \in [0{,}3; 3]\text{ m/s}$, $T \in [0{,}01; 10]\text{ s}$ y $\ell \in [0; 2]\text{ m}$, para evitar soluciones sin sentido físico (velocidades negativas en el límite libre o tamaños negativos). Si un parámetro queda pegado a una restricción se marca y no se le calcula intervalo de confianza.
- **Resultados globales.**
  - Lineal: $v = -0{,}214 + 0{,}795\,\bar s$. RMSE $0{,}225\text{ m/s}$, $R^2 = 0{,}53$.
  - Weidmann: $v_0 = 1{,}55\text{ m/s}$, $T = 0{,}56\text{ s}$, $\ell = 0{,}54\text{ m}$. RMSE $0{,}208\text{ m/s}$, $R^2 = 0{,}60$.
- **Interpretación.** $v_0 = 1{,}55\text{ m/s}$ es la velocidad a la que se tiende con espacio de sobra, coherente con la caminata libre del exp 01. $\ell = 0{,}54\text{ m}$ es el espaciamiento medio al que la velocidad llega a cero (bloqueo). $T = 0{,}56\text{ s}$ controla qué tan rápido se recupera la velocidad al ganar espacio. El modelo lineal tiene un intercepto negativo, lo que predice velocidades negativas bajo $\bar s = 0{,}27\text{ m}$, y crece sin límite, prediciendo más de $2\text{ m/s}$ para $\bar s > 2{,}8\text{ m}$: no tiene sentido físico en ninguno de los dos extremos.
- **Ajuste por experimento.** Dentro de un solo experimento el rango de $\bar s$ es estrecho y los dos modelos dan casi el mismo error. En el exp 01 la pendiente lineal es 0: a baja densidad la velocidad no depende del espacio. En los exp 06, 08 y 09 Weidmann queda con $v_0$ en su límite superior porque los datos no llegan a la zona libre y el parámetro no está identificado. Esto muestra que el modelo debe ajustarse con todo el rango de densidades.

## 11. Residuos e incertidumbre (secciones 7.5 y 7.6)
- **Lineal: patrón sistemático.** Los residuos medios son negativos para $\bar s < 0{,}8\text{ m}$ (hasta $-0{,}14\text{ m/s}$) y positivos entre 0,85 y 1,25 m (hasta $+0{,}06$). Es la firma de ajustar una recta a una curva.
- **Weidmann: sin patrón claro.** Los residuos medios quedan dentro de $\pm 0{,}04\text{ m/s}$ en todo el rango.
- **Heterocedasticidad en ambos.** La dispersión crece con $\bar s$ (de $0{,}11$ a $0{,}35\text{ m/s}$): a mayor espacio, cada persona camina a su velocidad preferida, que varía entre individuos.
- **Borde diagonal inferior.** Aparece porque la rapidez no puede ser negativa: cuando alguien está detenido, el residuo vale exactamente $-\hat v$.
- **Errores estándar** desde la diagonal de la matriz de covarianza de `curve_fit`, e IC95 como $\hat\theta \pm 1{,}96\,SE$. **Son demasiado optimistas**: suponen observaciones independientes, pero puntos sucesivos del mismo peatón y peatones vecinos del mismo frame están correlacionados. El número efectivo de observaciones independientes es mucho menor que 340.430, así que los intervalos reales son más anchos. Un ejemplo de esto es que los parámetros estimados solo con los experimentos de ajuste ($v_0 = 1{,}64$) caen muy fuera del IC95 global ($1{,}54$ a $1{,}56$).

## 12. Validación con datos no usados en el ajuste (sección 7.7)
- **Estrategia principal: experimentos completos reservados.** Se reservan los exp 03, 06 y 09 (densidad baja-media, media-alta y atasco) y se ajusta solo con los otros seis. Son corridas independientes, así que no hay fuga de información entre ajuste y evaluación.
- **Estrategia secundaria: bloques temporales.** En cada experimento se ajusta con el primer 70 % del tiempo y se evalúa en el 30 % final.
- **Por qué no al azar.** Separar puntos consecutivos de una misma trayectoria al azar pondría casi el mismo punto en los dos conjuntos y la evaluación saldría artificialmente buena.
- **Resultados.** En los experimentos reservados el RMSE de Weidmann es $0{,}214\text{ m/s}$ y el lineal $0{,}234\text{ m/s}$; en los bloques temporales, $0{,}238$ y $0{,}249$. Ambos modelos empeoran un poco fuera del ajuste, pero Weidmann sigue ganando y su error aumenta menos.

## 13. Flujo y densidad (sección 8)
- **Dos mediciones distintas.** $J/b$ cuenta cruces en la línea $x = 0$ y divide por el ancho $b = 5\text{ m}$. $q = \rho v$ combina la densidad y la velocidad media del área de 2 m alrededor de esa línea. Para que sean comparables se promedian dentro de las mismas ventanas de 10 s y solo en estado estacionario.
- **Resultado.** Coinciden dentro de 1 a 7 % en los exp 01 a 06, y se separan en los exp 07 (11 %), 08 (22 %) y 09 (35 %). En el atasco la densidad cambia mucho dentro de cada ventana, las personas se detienen y reanudan, y la relación $q = \rho v$ supone un flujo homogéneo y estacionario que ya no se cumple.
- **Capacidad.** El flujo específico llega a su máximo, $\approx 1{,}22\text{ peatones/(m·s)}$, alrededor de $\rho \approx 1{,}5$ a $2{,}1\text{ p/m}^2$ (exp 03 a 05) y luego baja aunque la densidad siga subiendo.

## 14. Relación estadística frente a causalidad
- Los datos muestran que la velocidad baja cuando el espaciamiento disminuye, pero no prueban que una cosa cause la otra. La densidad la fijaron los organizadores al cambiar los anchos de entrada y salida, y otros factores del montaje (la salida angosta en los exp 06 a 09, el cambio de geometría del exp 08, la fatiga o la repetición de las corridas) también pueden influir en la velocidad.
