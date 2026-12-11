"""Cálculos cinemáticos vectorizados con NumPy (Lab 2, sección 5.2).

Todas las operaciones trabajan sobre arreglos completos. Para no mezclar trayectorias,
cada diferencia se acepta solo si las dos filas pertenecen al mismo experimento y al mismo peatón.
"""

import numpy as np
import pandas as pd


def _misma_trayectoria(exp_codes: np.ndarray, ids: np.ndarray, desfase: int = 1) -> np.ndarray:
    """True en la posición i si la fila i y la fila i+desfase son del mismo peatón y experimento."""
    return (exp_codes[desfase:] == exp_codes[:-desfase]) & (ids[desfase:] == ids[:-desfase])


def rapidez_tramos(grupo: np.ndarray, frame: np.ndarray, x: np.ndarray, y: np.ndarray,
                   fps: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Núcleo NumPy puro: rapidez de cada tramo consecutivo dentro de la misma trayectoria.

    grupo identifica la trayectoria (peatón) de cada fila. Devuelve (índices de inicio, d, v).
    """
    valido = grupo[1:] == grupo[:-1]
    dt = np.diff(frame) / fps
    valido &= dt > 0
    d = np.hypot(np.diff(x), np.diff(y))
    idx = np.flatnonzero(valido)
    return idx, d[idx], d[idx] / dt[idx]


class CinematicaVectorizada:
    """Distancia, rapidez y variación temporal de la rapidez con operaciones elemento a elemento."""

    def calcular_tramos(self, obs: pd.DataFrame) -> pd.DataFrame:
        """Un tramo por cada par de observaciones consecutivas de un mismo peatón.

        d_i  = sqrt((x_{i+1}-x_i)^2 + (y_{i+1}-y_i)^2)
        dt_i = (frame_{i+1} - frame_i) / FPS
        v_i  = d_i / dt_i
        La rapidez se asocia al instante medio del tramo, t_i + dt_i/2, porque es una
        velocidad promedio entre dos instantes y no la velocidad en t_i.
        """
        exp = obs["experimento"].cat.codes.to_numpy()
        ids = obs["id"].to_numpy()
        frame = obs["frame"].to_numpy()
        x = obs["x"].to_numpy()
        y = obs["y"].to_numpy()
        fps = obs["fps"].to_numpy()

        valido = _misma_trayectoria(exp, ids)
        dx = np.diff(x)
        dy = np.diff(y)
        d = np.hypot(dx, dy)
        dt = np.diff(frame) / fps[:-1]
        valido &= dt > 0                                  # nunca se divide por cero

        idx = np.flatnonzero(valido)                      # índice de la observación inicial de cada tramo
        t_ini = frame[idx] / fps[idx]
        tramos = pd.DataFrame({
            "experimento": obs["experimento"].to_numpy()[idx],
            "id": ids[idx],
            "frame_ini": frame[idx],
            "frame_fin": frame[idx + 1],
            "dt_s": dt[idx],
            "t_medio_s": t_ini + dt[idx] / 2.0,
            "x_medio": (x[idx] + x[idx + 1]) / 2.0,
            "y_medio": (y[idx] + y[idx + 1]) / 2.0,
            "d_m": d[idx],
            "v_m_s": d[idx] / dt[idx],
        })
        tramos["experimento"] = tramos["experimento"].astype(obs["experimento"].dtype)
        return tramos

    def calcular_aceleracion(self, tramos: pd.DataFrame) -> np.ndarray:
        """Tasa de variación de la rapidez entre tramos consecutivos del mismo peatón.

        a_i = (v_{i+1} - v_i) / (t_{i+1} - t_i), con t = instante medio de cada tramo.
        Usar el instante medio corrige el caso de intervalos desiguales (huecos por frames
        eliminados). Es la aceleración tangencial, no la aceleración vectorial completa.
        Se asigna al tramo i; el último tramo de cada peatón queda en NaN.
        """
        exp = tramos["experimento"].cat.codes.to_numpy()
        ids = tramos["id"].to_numpy()
        v = tramos["v_m_s"].to_numpy()
        t = tramos["t_medio_s"].to_numpy()

        a = np.full(v.shape, np.nan)
        valido = _misma_trayectoria(exp, ids)
        dt = np.diff(t)
        valido &= dt > 0
        a[:-1][valido] = np.diff(v)[valido] / dt[valido]
        return a

    def velocidad_centrada(self, obs: pd.DataFrame, ventana_s: float) -> np.ndarray:
        """Rapidez en el instante exacto de cada observación, con diferencia centrada.

        v_i = |p_{i+h} - p_{i-h}| / (t_{i+h} - t_{i-h}), h = (ventana/2) en frames.
        Se usa para emparejar la rapidez con el espaciamiento medido en el MISMO frame
        (sección 7.1) y filtra el balanceo de la cabeza que domina a escala de 1 frame.
        Si alguno de los dos extremos cae fuera de la trayectoria, el valor queda en NaN.
        """
        exp = obs["experimento"].cat.codes.to_numpy()
        ids = obs["id"].to_numpy()
        frame = obs["frame"].to_numpy()
        x = obs["x"].to_numpy()
        y = obs["y"].to_numpy()
        fps = obs["fps"].to_numpy()

        h = max(1, int(round(ventana_s * float(np.median(fps)) / 2.0)))
        n = len(obs)
        v = np.full(n, np.nan)
        if n <= 2 * h:
            return v

        centro = np.arange(h, n - h)
        atras, adelante = centro - h, centro + h
        ok = (exp[atras] == exp[adelante]) & (ids[atras] == ids[adelante])
        # Si hubo frames eliminados, el tramo puede ser más largo que la ventana: se tolera hasta el doble
        dframe = frame[adelante] - frame[atras]
        ok &= (dframe > 0) & (dframe <= 4 * h)
        c, a, b = centro[ok], atras[ok], adelante[ok]
        dt = (frame[b] - frame[a]) / fps[c]
        v[c] = np.hypot(x[b] - x[a], y[b] - y[a]) / dt
        return v

    def metricas_por_peaton(self, obs: pd.DataFrame, tramos: pd.DataFrame) -> pd.DataFrame:
        """Indicadores individuales del Lab 1 recalculados con groupby (para verificar consistencia)."""
        g_tramos = tramos.groupby(["experimento", "id"], observed=True)
        g_obs = obs.groupby(["experimento", "id"], observed=True)

        res = pd.DataFrame({
            "Dr_m": g_tramos["d_m"].sum(),
            "n_obs": g_obs.size(),
        })
        primero = g_obs[["frame", "x", "y", "fps"]].first()
        ultimo = g_obs[["frame", "x", "y"]].last()
        res["T_s"] = (ultimo["frame"] - primero["frame"]) / primero["fps"]
        res["D_m"] = np.hypot(ultimo["x"] - primero["x"], ultimo["y"] - primero["y"])
        res["v_media_m_s"] = np.where(res["T_s"] > 0, res["Dr_m"] / res["T_s"].where(res["T_s"] > 0), 0.0)
        res["E"] = np.where(res["Dr_m"] > 0, res["D_m"] / res["Dr_m"].where(res["Dr_m"] > 0), 0.0)
        res["v_mediana_inst_m_s"] = g_tramos["v_m_s"].median()
        return res.reset_index()
