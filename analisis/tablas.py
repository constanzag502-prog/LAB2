"""Construcción de la tabla de observaciones con Pandas y validación de los datos (Lab 2, sección 4.2)."""

import numpy as np
import pandas as pd

from models.experimento import Experimento


class ConstructorTablas:
    """Convierte los experimentos del Lab 1 (objetos) en un único DataFrame largo de observaciones.

    Cada fila es una observación válida: experimento, peatón, frame, tiempo y posición.
    Desde aquí en adelante todos los cálculos del Lab 2 trabajan sobre DataFrames y arreglos de NumPy.
    """

    COLUMNAS = ["experimento", "id", "frame", "t_s", "x", "y", "fps"]

    def construir(self, experimentos: list[Experimento]) -> pd.DataFrame:
        bloques = []
        for exp in experimentos:
            # Se recorren los objetos una sola vez para pasar a columnas; el resto es vectorizado
            ids, frames, xs, ys = [], [], [], []
            for t in exp.trayectorias:
                n = len(t.observaciones)
                ids.append(np.full(n, t.id_peaton, dtype=np.int64))
                frames.append(np.fromiter((o.frame for o in t.observaciones), dtype=np.int64, count=n))
                xs.append(np.fromiter((o.x for o in t.observaciones), dtype=float, count=n))
                ys.append(np.fromiter((o.y for o in t.observaciones), dtype=float, count=n))
            if not ids:
                continue
            df = pd.DataFrame({
                "experimento": exp.nombre,
                "id": np.concatenate(ids),
                "frame": np.concatenate(frames),
                "x": np.concatenate(xs),
                "y": np.concatenate(ys),
            })
            df["fps"] = exp.fps
            df["t_s"] = df["frame"] / exp.fps
            bloques.append(df)

        tabla = pd.concat(bloques, ignore_index=True)
        tabla["experimento"] = tabla["experimento"].astype("category")
        # Orden temporal garantizado: experimento, peatón y frame
        tabla = tabla.sort_values(["experimento", "id", "frame"], kind="mergesort").reset_index(drop=True)
        return tabla[self.COLUMNAS]


class ValidadorDatos:
    """Verificaciones de la sección 4.2 sobre la tabla ya construida.

    Ninguna verificación elimina datos por sí sola: deja un reporte para documentar las decisiones.
    """

    def __init__(self, v_libre_min: float = 1.0, v_libre_max: float = 1.8, min_obs: int = 10):
        # Rango plausible de la velocidad de caminata libre (literatura: ~1,34 ± 0,26 m/s).
        # Se usa para chequear unidades y FPS en el experimento menos denso: con un FPS equivocado
        # (por ejemplo 16 en vez de 25) la velocidad libre saldría fuera de este rango.
        self.v_libre_min = v_libre_min
        self.v_libre_max = v_libre_max
        self.min_obs = min_obs

    def validar(self, obs: pd.DataFrame, experimentos: list[Experimento]) -> pd.DataFrame:
        reportes_lab1 = {e.nombre: e.reporte_validacion for e in experimentos}
        filas = []
        for nombre, g in obs.groupby("experimento", observed=True):
            mismo_peaton = g["id"].to_numpy()[1:] == g["id"].to_numpy()[:-1]
            dframe = np.diff(g["frame"].to_numpy())[mismo_peaton]
            fps = float(g["fps"].iloc[0])

            # Duplicados (mismo peatón y frame) y orden temporal dentro de cada peatón
            duplicados = int(g.duplicated(["id", "frame"]).sum())
            no_crecientes = int((dframe <= 0).sum())
            # Frames faltantes: saltos de más de 1 frame dentro de una trayectoria
            huecos = dframe[dframe > 1]
            frames_faltantes = int((huecos - 1).sum())

            # Observaciones por peatón
            n_por_peaton = g.groupby("id").size()

            # Chequeo de unidades y FPS: velocidad media de cada peatón en caminata libre
            # (exp 01 es el de menor densidad). Si el FPS estuviera mal, saldría fuera de rango.
            dx = np.diff(g["x"].to_numpy())[mismo_peaton]
            dy = np.diff(g["y"].to_numpy())[mismo_peaton]
            dt = dframe / fps
            v = np.hypot(dx, dy)[dt > 0] / dt[dt > 0]
            v_mediana = float(np.median(v)) if v.size else float("nan")

            rep = reportes_lab1.get(nombre, {})
            filas.append({
                "experimento": nombre,
                "fps_cabecera": rep.get("fps_cabecera"),
                "fps_utilizado": fps,
                "observaciones_validas": int(len(g)),
                "peatones_validos": int(g["id"].nunique()),
                "frames_desordenados_en_archivo": rep.get("frames_desordenados_en_archivo", np.nan),
                "duplicados_eliminados_lab1": rep.get("detalle_descartes_observaciones", {}).get("duplicados_espaciotemporales", np.nan),
                "duplicados_restantes": duplicados,
                "dt_no_positivos": no_crecientes,
                "tramos_con_hueco": int(huecos.size),
                "frames_faltantes": frames_faltantes,
                "dt_min_s": round(float(dt.min()), 4) if dt.size else np.nan,
                "dt_max_s": round(float(dt.max()), 4) if dt.size else np.nan,
                "peatones_con_pocas_obs": int((n_por_peaton < self.min_obs).sum()),
                "obs_min_por_peaton": int(n_por_peaton.min()),
                "x_min": round(float(g["x"].min()), 3), "x_max": round(float(g["x"].max()), 3),
                "y_min": round(float(g["y"].min()), 3), "y_max": round(float(g["y"].max()), 3),
                "v_mediana_1frame_m_s": round(v_mediana, 4),
                "obs_quitadas_por_salto_lab1": rep.get("observaciones_quitadas_por_salto", np.nan),
                "trayectorias_descartadas_lab1": rep.get("trayectorias_descartadas_total", np.nan),
            })
        tabla = pd.DataFrame(filas)
        # El experimento con mayor rapidez mediana es el más cercano a caminata libre
        libre = tabla["v_mediana_1frame_m_s"].idxmax()
        tabla["experimento_mas_libre"] = False
        tabla.loc[libre, "experimento_mas_libre"] = True
        v_libre = tabla.loc[libre, "v_mediana_1frame_m_s"]
        tabla["chequeo_fps_unidades"] = ("velocidad libre plausible"
                                         if self.v_libre_min <= v_libre <= self.v_libre_max
                                         else "REVISAR fps/unidades")
        return tabla
