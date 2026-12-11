"""Mapas de ocupación del corredor con NumPy (sección 6.1)."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class MapaExperimento:
    nombre: str
    bordes_x: np.ndarray
    bordes_y: np.ndarray
    frecuencia: np.ndarray        # observaciones acumuladas por celda (todas las del experimento)
    densidad_media: np.ndarray    # peatones por m² promedio en el tiempo
    velocidad_media: np.ndarray   # rapidez media de los tramos que pasan por la celda
    n_frames: int


class MapaOcupacion:
    """Cuadrícula sobre el corredor, agregada con np.histogram2d.

    Se distinguen dos magnitudes:
      - Frecuencia acumulada: cuántas observaciones cayeron en la celda en todo el experimento.
        Depende de la duración del registro y no es una densidad.
      - Densidad media: frecuencia / (n_frames · área de la celda), en peatones/m².
        Es el promedio temporal de la densidad instantánea en esa celda, comparable entre experimentos.
    """

    def __init__(self, celda_m: float, lim_x: tuple[float, float], lim_y: tuple[float, float]):
        self.celda = celda_m
        self.bordes_x = np.arange(lim_x[0], lim_x[1] + celda_m / 2, celda_m)
        self.bordes_y = np.arange(lim_y[0], lim_y[1] + celda_m / 2, celda_m)

    def calcular(self, obs: pd.DataFrame, tramos: pd.DataFrame) -> list[MapaExperimento]:
        mapas = []
        for nombre, g in obs.groupby("experimento", observed=True):
            frecuencia, _, _ = np.histogram2d(g["x"], g["y"], bins=[self.bordes_x, self.bordes_y])
            n_frames = int(g["frame"].nunique())
            densidad = frecuencia / (n_frames * self.celda ** 2)

            tr = tramos[tramos["experimento"] == nombre]
            suma_v, _, _ = np.histogram2d(tr["x_medio"], tr["y_medio"],
                                          bins=[self.bordes_x, self.bordes_y], weights=tr["v_m_s"])
            cuenta_v, _, _ = np.histogram2d(tr["x_medio"], tr["y_medio"], bins=[self.bordes_x, self.bordes_y])
            with np.errstate(invalid="ignore", divide="ignore"):
                vel = np.where(cuenta_v >= 20, suma_v / cuenta_v, np.nan)   # celdas con pocos datos: sin valor

            mapas.append(MapaExperimento(str(nombre), self.bordes_x, self.bordes_y,
                                         frecuencia, densidad, vel, n_frames))
        return mapas

    @staticmethod
    def a_tabla(mapas: list[MapaExperimento]) -> pd.DataFrame:
        """Formato largo (una fila por celda) para exportar a CSV."""
        bloques = []
        for m in mapas:
            cx = (m.bordes_x[:-1] + m.bordes_x[1:]) / 2
            cy = (m.bordes_y[:-1] + m.bordes_y[1:]) / 2
            X, Y = np.meshgrid(cx, cy, indexing="ij")
            bloques.append(pd.DataFrame({
                "experimento": m.nombre, "x_centro": X.ravel(), "y_centro": Y.ravel(),
                "frecuencia_acumulada": m.frecuencia.ravel(),
                "densidad_media_1_m2": m.densidad_media.ravel(),
                "v_media_m_s": m.velocidad_media.ravel(),
            }))
        return pd.concat(bloques, ignore_index=True)

    @staticmethod
    def resumen_zonas(mapas: list[MapaExperimento]) -> pd.DataFrame:
        """Relación ocupación-velocidad: celdas ordenadas por densidad media, en cuartiles."""
        filas = []
        for m in mapas:
            d = m.densidad_media.ravel()
            v = m.velocidad_media.ravel()
            ok = (d > 0) & ~np.isnan(v)
            if ok.sum() < 8:
                continue
            d, v = d[ok], v[ok]
            cortes = np.quantile(d, [0, 0.25, 0.5, 0.75, 1.0])
            grupo = np.clip(np.searchsorted(cortes, d, side="right") - 1, 0, 3)
            i_max = np.unravel_index(np.nanargmax(m.densidad_media), m.densidad_media.shape)
            fila = {
                "experimento": m.nombre,
                "x_celda_max_densidad": float((m.bordes_x[i_max[0]] + m.bordes_x[i_max[0] + 1]) / 2),
                "y_celda_max_densidad": float((m.bordes_y[i_max[1]] + m.bordes_y[i_max[1] + 1]) / 2),
                "densidad_max_celda_1_m2": float(m.densidad_media[i_max]),
                "correlacion_densidad_velocidad": float(np.corrcoef(d, v)[0, 1]),
            }
            for q in range(4):
                fila[f"v_media_cuartil_densidad_{q + 1}_m_s"] = float(v[grupo == q].mean())
            filas.append(fila)
        return pd.DataFrame(filas)
