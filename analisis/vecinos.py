"""Espaciamiento local respecto de los K vecinos más cercanos (sección 7.1)."""

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree


class CalculadorEspaciamiento:
    """Para cada peatón y frame: distancia media a sus K vecinos más cercanos, s̄_K.

    Decisiones de geometría y bordes:
      - Los vecinos se buscan solo entre peatones del MISMO experimento y del MISMO frame.
      - La distancia es euclidiana en el plano. El corredor es cerrado por las paredes y no
        es periódico, así que no se conectan peatones a través de los extremos (no hay
        "envoltura" del pasillo como en simulaciones con borde periódico).
      - Solo se analizan peatones dentro de una región central en x. Cerca de la entrada o la
        salida los vecinos quedan todos hacia un lado y s̄ se sobreestima. Los vecinos sí se
        buscan en todo el corredor, para no recortar artificialmente el vecindario.
      - Si en el frame hay menos de K+1 peatones, s̄_K no está definido y no se calcula
        (en el experimento 01, de baja densidad, esto deja fuera muchos frames).
      - Se toma 1 de cada `paso_frames` frames: frames contiguos están casi repetidos y solo
        inflarían el número de puntos sin aportar información independiente.
    """

    def __init__(self, k: int = 10, paso_frames: int = 5, x_region: tuple[float, float] = (-3.0, 3.0)):
        self.k = k
        self.paso = paso_frames
        self.x_region = x_region

    def calcular(self, obs: pd.DataFrame, v_centrada: np.ndarray) -> tuple[pd.DataFrame, pd.DataFrame]:
        tabla = obs.assign(v_m_s=v_centrada)
        tabla = tabla[tabla["frame"] % self.paso == 0]
        tabla = tabla.sort_values(["experimento", "frame"], kind="mergesort")

        exp = tabla["experimento"].cat.codes.to_numpy()
        frame = tabla["frame"].to_numpy()
        xy = tabla[["x", "y"]].to_numpy()
        n = len(tabla)

        # Bloques contiguos de (experimento, frame) para recorrer frame a frame sin groupby lento
        corte = np.flatnonzero((exp[1:] != exp[:-1]) | (frame[1:] != frame[:-1])) + 1
        inicios = np.concatenate(([0], corte))
        finales = np.concatenate((corte, [n]))

        s_media = np.full(n, np.nan)
        s_primero = np.full(n, np.nan)
        n_en_frame = np.zeros(n, dtype=int)
        frames_sin_vecinos = 0
        for a, b in zip(inicios, finales):
            m = b - a
            n_en_frame[a:b] = m
            if m < self.k + 1:
                frames_sin_vecinos += 1
                continue
            arbol = cKDTree(xy[a:b])
            dist, _ = arbol.query(xy[a:b], k=self.k + 1)    # la primera columna es el propio peatón (0 m)
            s_media[a:b] = dist[:, 1:].mean(axis=1)
            s_primero[a:b] = dist[:, 1]

        tabla = tabla.assign(s_k_m=s_media, s_1_m=s_primero, n_peatones_frame=n_en_frame)
        en_region = tabla["x"].between(*self.x_region)
        pares = tabla[en_region & tabla["s_k_m"].notna() & tabla["v_m_s"].notna()]
        pares = pares[["experimento", "id", "frame", "t_s", "x", "y", "n_peatones_frame",
                       "s_1_m", "s_k_m", "v_m_s"]].reset_index(drop=True)

        reporte = (tabla.assign(en_region=en_region, con_s=tabla["s_k_m"].notna(), con_v=tabla["v_m_s"].notna())
                   .groupby("experimento", observed=True)
                   .agg(obs_muestreadas=("id", "size"), en_region=("en_region", "sum"),
                        con_espaciamiento=("con_s", "sum"), con_velocidad=("con_v", "sum"),
                        frames=("frame", "nunique"))
                   .reset_index())
        reporte = reporte.merge(pares.groupby("experimento", observed=True).size().rename("pares_validos").reset_index(),
                                on="experimento", how="left")
        reporte["pares_validos"] = reporte["pares_validos"].fillna(0).astype(int)
        return pares, reporte


