"""Comparación de la implementación del Lab 1 (bucles, map/filter) contra la versión NumPy (sección 5.3)."""

import time

import numpy as np
import pandas as pd

from analisis.cinematica import CinematicaVectorizada, rapidez_tramos
from models.experimento import Experimento


class ComparadorImplementaciones:
    """Mide tiempo y verifica que ambas implementaciones entreguen las mismas velocidades.

    Operación comparada: rapidez de cada tramo consecutivo (v = d / dt) para todos los
    peatones de un experimento, con los datos ya cargados en memoria en ambos casos.
      - Lab 1: Trayectoria.velocidades(), un objeto Observacion por punto, zip + map + filter.
      - Lab 2: rapidez_tramos(), np.diff + np.hypot sobre arreglos completos.
    Se mide solo el cálculo, no la lectura ni la construcción de tablas, para comparar lo mismo.
    Cada medición se repite varias veces y se reporta la mediana (robusta a interrupciones
    del sistema operativo) junto al mínimo y la desviación estándar.
    """

    def __init__(self, repeticiones: int = 7):
        self.repeticiones = max(3, repeticiones)
        self.cinematica = CinematicaVectorizada()

    @staticmethod
    def _velocidades_lab1(exp: Experimento) -> np.ndarray:
        return np.array([v for t in exp.trayectorias for v in t.velocidades(exp.fps)])

    @staticmethod
    def _velocidades_lab2(ids, frame, x, y, fps) -> np.ndarray:
        return rapidez_tramos(ids, frame, x, y, fps)[2]

    def _medir(self, funcion, *args) -> tuple[np.ndarray, np.ndarray]:
        tiempos = []
        resultado = None
        for _ in range(self.repeticiones):
            t0 = time.perf_counter()
            resultado = funcion(*args)
            tiempos.append(time.perf_counter() - t0)
        return resultado, np.array(tiempos)

    def comparar(self, experimentos: list[Experimento], obs: pd.DataFrame) -> pd.DataFrame:
        filas = []
        for exp in experimentos:
            obs_exp = obs[obs["experimento"] == exp.nombre].copy()
            obs_exp["experimento"] = obs_exp["experimento"].cat.remove_unused_categories()

            v1, t1 = self._medir(self._velocidades_lab1, exp)
            arreglos = (obs_exp["id"].to_numpy(), obs_exp["frame"].to_numpy(),
                        obs_exp["x"].to_numpy(), obs_exp["y"].to_numpy(), exp.fps)
            v2, t2 = self._medir(self._velocidades_lab2, *arreglos)

            mismo_largo = v1.shape == v2.shape
            dif_max = float(np.max(np.abs(v1 - v2))) if mismo_largo and v1.size else float("nan")
            filas.append({
                "experimento": exp.nombre,
                "n_observaciones": int(len(obs_exp)),
                "n_tramos": int(v2.size),
                "repeticiones": self.repeticiones,
                "t_lab1_mediana_s": float(np.median(t1)),
                "t_lab1_min_s": float(t1.min()),
                "t_lab1_std_s": float(t1.std(ddof=1)),
                "t_numpy_mediana_s": float(np.median(t2)),
                "t_numpy_min_s": float(t2.min()),
                "t_numpy_std_s": float(t2.std(ddof=1)),
                "aceleracion_x": float(np.median(t1) / np.median(t2)) if np.median(t2) > 0 else float("nan"),
                "mismo_numero_de_tramos": bool(mismo_largo),
                "diferencia_max_m_s": dif_max,
                "resultados_consistentes": bool(mismo_largo and np.allclose(v1, v2, rtol=1e-9, atol=1e-9)),
            })
        return pd.DataFrame(filas)
