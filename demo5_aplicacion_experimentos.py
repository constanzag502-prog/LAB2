"""
DEMO 5 - Aplicación en análisis de datos
Pipeline de "adquisición" de los 9 experimentos de trayectorias peatonales (Laboratorio 1):
cada archivo se "descarga" desde un servidor remoto (latencia simulada de 0.8 a 2.0 s)
y luego se procesa (cantidad de peatones y velocidad media).

- Secuencial: descarga 1, procesa 1, descarga 2, procesa 2, ...
- Asíncrono: las 9 descargas ocurren concurrentes; cada archivo se procesa apenas llega.
  La lectura del archivo (que bloquea) se manda a un hilo con asyncio.to_thread.

Si existe la carpeta ./data con los traj_UNI_CORR_500_XX.txt se usan los datos reales;
si no, se generan datos sintéticos para que la demo funcione en cualquier computador.

Ejecutar:  python demo5_aplicacion_experimentos.py
"""
import asyncio
import math
import random
import time
from pathlib import Path

CARPETA = Path("data")
EXPERIMENTOS = [f"traj_UNI_CORR_500_{n:02d}" for n in range(1, 10)]
random.seed(7)
LATENCIA = {e: round(random.uniform(0.8, 2.0), 2) for e in EXPERIMENTOS}


def leer_y_procesar(nombre):
    """Lee el archivo (o genera datos) y devuelve (peatones, velocidad media en m/s)."""
    ruta = CARPETA / f"{nombre}.txt"
    trayectorias = {}
    if ruta.exists():
        fps = 25.0
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                if linea.startswith("#") or not linea.strip():
                    continue
                pid, frame, x, y = linea.split()[:4]
                trayectorias.setdefault(int(pid), []).append((int(frame), float(x), float(y)))
    else:
        fps = 25.0
        rnd = random.Random(nombre)
        for pid in range(rnd.randint(150, 900)):
            v = rnd.uniform(0.3, 1.5)
            trayectorias[pid] = [(f, 4.6 - v * f / fps, 2.5) for f in range(0, 250, 5)]
    velocidades = []
    for obs in trayectorias.values():
        obs.sort()
        dist = sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(obs, obs[1:]))
        t = (obs[-1][0] - obs[0][0]) / fps
        if t > 0:
            velocidades.append(dist / t)
    return len(trayectorias), sum(velocidades) / len(velocidades)


# ---------- Secuencial ----------
def pipeline_secuencial():
    resultados = {}
    for e in EXPERIMENTOS:
        time.sleep(LATENCIA[e])                # "descarga"
        resultados[e] = leer_y_procesar(e)     # procesamiento
    return resultados


# ---------- Asíncrono ----------
async def adquirir(e, t0):
    await asyncio.sleep(LATENCIA[e])                           # descarga concurrente
    res = await asyncio.to_thread(leer_y_procesar, e)          # trabajo bloqueante fuera del loop
    print(f"  [{time.perf_counter() - t0:4.1f} s] {e}: {res[0]:4d} peatones, v media {res[1]:.2f} m/s")
    return e, res

async def pipeline_async():
    t0 = time.perf_counter()
    pares = await asyncio.gather(*(adquirir(e, t0) for e in EXPERIMENTOS))
    return dict(pares)


if __name__ == "__main__":
    origen = "datos reales de ./data" if CARPETA.exists() else "datos sintéticos (no se encontró ./data)"
    print(f"Fuente: {origen}")
    print(f"Latencias simuladas: suma {sum(LATENCIA.values()):.1f} s, máxima {max(LATENCIA.values()):.1f} s\n")

    t0 = time.perf_counter(); r1 = pipeline_secuencial(); t_seq = time.perf_counter() - t0
    print(f"Secuencial: {t_seq:.1f} s\n")

    print("Asíncrono (cada experimento se procesa apenas llega):")
    t0 = time.perf_counter(); r2 = asyncio.run(pipeline_async()); t_as = time.perf_counter() - t0
    print(f"Asíncrono: {t_as:.1f} s")
    print(f"\nMismos resultados: {r1 == r2}   Aceleración: {t_seq / t_as:.1f}x")
