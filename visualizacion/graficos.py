"""Visualizaciones científicas del Laboratorio 2 (sección 6), generadas con Matplotlib."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "font.size": 9, "axes.titlesize": 10,
    "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False,
})


def _etiqueta(nombre: str) -> str:
    """traj_UNI_CORR_500_03 -> Exp 03"""
    return "Exp " + str(nombre)[-2:]


class GraficadorCientifico:
    """Una función por visualización exigida. Todas guardan PNG y devuelven la ruta."""

    def __init__(self, carpeta: Path, semilla: int = 42):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.rng = np.random.default_rng(semilla)
        self.cmap = plt.get_cmap("viridis")

    def _guardar(self, fig, nombre: str) -> Path:
        ruta = self.carpeta / nombre
        fig.tight_layout()
        fig.savefig(ruta)
        plt.close(fig)
        return ruta

    def _colores(self, n: int):
        return [self.cmap(i / max(1, n - 1)) for i in range(n)]

    # 1. Trayectorias espaciales
    def trayectorias(self, obs: pd.DataFrame, max_peatones: int = 60) -> Path:
        exps = list(obs["experimento"].cat.categories)
        fig, axes = plt.subplots(3, 3, figsize=(13, 8.5), sharex=True, sharey=True)
        for ax, nombre in zip(axes.ravel(), exps):
            g = obs[obs["experimento"] == nombre]
            ids = g["id"].unique()
            elegidos = self.rng.choice(ids, size=min(max_peatones, ids.size), replace=False)
            for i, pid in enumerate(elegidos):
                t = g[g["id"] == pid]
                ax.plot(t["x"], t["y"], lw=0.6, alpha=0.7, color=self.cmap(i / len(elegidos)))
            ax.set_title(f"{_etiqueta(nombre)} ({min(max_peatones, ids.size)} de {ids.size} peatones)")
            ax.set_aspect("equal")
        for ax in axes[-1]:
            ax.set_xlabel("x [m]")
        for ax in axes[:, 0]:
            ax.set_ylabel("y [m]")
        fig.suptitle("Trayectorias espaciales en el corredor (muestra aleatoria por experimento)")
        return self._guardar(fig, "01_trayectorias.png")

    # 2. Histograma de velocidades
    def histograma(self, tramos: pd.DataFrame, por_peaton: pd.DataFrame) -> Path:
        exps = list(tramos["experimento"].cat.categories)
        colores = self._colores(len(exps))
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8))
        bins = np.linspace(0, 2.6, 80)
        for c, nombre in zip(colores, exps):
            v = tramos.loc[tramos["experimento"] == nombre, "v_suavizada_m_s"].dropna()
            a1.hist(v, bins=bins, density=True, histtype="step", lw=1.4, color=c, label=_etiqueta(nombre))
            vp = por_peaton.loc[por_peaton["experimento"] == nombre, "v_media_m_s"]
            a2.hist(vp, bins=np.linspace(0, 2.2, 45), density=True, histtype="step", lw=1.4, color=c,
                    label=_etiqueta(nombre))
        a1.set(title="Rapidez instantánea suavizada (media móvil 1 s)", xlabel="Rapidez [m/s]",
               ylabel="Densidad de probabilidad [s/m]")
        a2.set(title="Rapidez media por peatón (una observación por persona)", xlabel="Rapidez [m/s]",
               ylabel="Densidad de probabilidad [s/m]")
        a1.legend(ncol=3, fontsize=7)
        a2.legend(ncol=3, fontsize=7)
        fig.suptitle("Distribución de velocidades por experimento")
        return self._guardar(fig, "02_histograma_velocidades.png")

    # 3. Diagrama de caja por experimento
    def cajas(self, tramos: pd.DataFrame, atipicos: pd.DataFrame) -> Path:
        exps = list(tramos["experimento"].cat.categories)
        datos = [tramos.loc[tramos["experimento"] == e, "v_m_s"].to_numpy() for e in exps]
        fig, ax = plt.subplots(figsize=(12, 5))
        bp = ax.boxplot(datos, whis=1.5, showfliers=True, patch_artist=True, widths=0.6,
                        flierprops=dict(marker=".", markersize=1.5, alpha=0.15, markeredgecolor="0.4"),
                        medianprops=dict(color="black"))
        for caja, c in zip(bp["boxes"], self._colores(len(exps))):
            caja.set_facecolor(c)
            caja.set_alpha(0.75)
        etiquetas = []
        for e in exps:
            pct = atipicos.loc[atipicos["experimento"] == e, "pct_atipicos"]
            etiquetas.append(f"{_etiqueta(e)}\n{pct.iloc[0]:.1f}% atíp." if len(pct) else _etiqueta(e))
        ax.set_xticks(range(1, len(exps) + 1), etiquetas)
        ax.set(title="Rapidez por tramo (1 frame): dispersión y valores atípicos según criterio 1,5·IQR",
               ylabel="Rapidez [m/s]", ylim=(0, 4.1))
        return self._guardar(fig, "03_boxplot_velocidad_experimentos.png")

    # 4. Serie temporal de velocidad
    def serie_temporal(self, tramos: pd.DataFrame, serie_exp: pd.DataFrame, suavizados: dict[int, np.ndarray],
                       experimentos_muestra: list[str]) -> Path:
        fig = plt.figure(figsize=(13, 8))
        gs = fig.add_gridspec(2, len(experimentos_muestra))
        for j, nombre in enumerate(experimentos_muestra):
            ax = fig.add_subplot(gs[0, j])
            g = tramos[tramos["experimento"] == nombre]
            largos = g.groupby("id").size()
            pid = largos.index[np.argsort(largos.to_numpy())[len(largos) // 2]]   # peatón de largo típico
            sel = (tramos["experimento"] == nombre) & (tramos["id"] == pid)
            t = tramos.loc[sel, "t_medio_s"]
            ax.plot(t, tramos.loc[sel, "v_m_s"], color="0.7", lw=0.8, label="Original (1 frame)")
            for (k, vs), c in zip(sorted(suavizados.items()), ["tab:blue", "tab:orange", "tab:red"]):
                ax.plot(t, vs[sel.to_numpy()], lw=1.4, color=c, label=f"Media móvil k={k}")
            ax.set(title=f"{_etiqueta(nombre)}, peatón {pid}", xlabel="Tiempo [s]", ylabel="Rapidez [m/s]")
            if j == 0:
                ax.legend(fontsize=7)
        ax = fig.add_subplot(gs[1, :])
        for c, (nombre, s) in zip(self._colores(serie_exp["experimento"].nunique()),
                                  serie_exp.groupby("experimento", observed=True)):
            ax.plot(s["bin_s"], s["v_media_m_s"], color=c, lw=0.6, alpha=0.4)
            ax.plot(s["bin_s"], s["v_media_suavizada_m_s"], color=c, lw=1.6, label=_etiqueta(nombre))
        ax.set(title="Rapidez media del experimento por segundo (línea fina: original; gruesa: media móvil 5 s)",
               xlabel="Tiempo [s]", ylabel="Rapidez media [m/s]")
        ax.legend(ncol=9, fontsize=7, loc="upper right")
        fig.suptitle("Serie temporal de la rapidez: señal original y suavizada")
        return self._guardar(fig, "04_serie_temporal_velocidad.png")

    # 5. Mapa de calor espacial
    def mapas_calor(self, mapas) -> list[Path]:
        rutas = []
        for campo, titulo, unidad, nombre_png in (
                ("densidad_media", "Densidad media de ocupación por celda", "peatones/m²", "05_mapa_calor_densidad.png"),
                ("frecuencia", "Frecuencia acumulada de observaciones por celda", "observaciones",
                 "05b_mapa_calor_frecuencia.png"),
                ("velocidad_media", "Rapidez media por celda", "m/s", "05c_mapa_velocidad.png")):
            fig, axes = plt.subplots(3, 3, figsize=(13, 8), sharex=True, sharey=True)
            vmax = np.nanmax([np.nanmax(getattr(m, campo)) for m in mapas])
            for ax, m in zip(axes.ravel(), mapas):
                z = getattr(m, campo).T
                if campo == "frecuencia":
                    im = ax.pcolormesh(m.bordes_x, m.bordes_y, np.where(z > 0, z, np.nan),
                                       norm=LogNorm(vmin=1, vmax=vmax), cmap="magma")
                else:
                    im = ax.pcolormesh(m.bordes_x, m.bordes_y, z, vmin=0, vmax=vmax,
                                       cmap="magma" if campo == "densidad_media" else "viridis")
                ax.set_title(f"{_etiqueta(m.nombre)} ({m.n_frames} frames)")
                ax.set_aspect("equal")
            for ax in axes[-1]:
                ax.set_xlabel("x [m]")
            for ax in axes[:, 0]:
                ax.set_ylabel("y [m]")
            fig.colorbar(im, ax=axes, shrink=0.8, label=unidad)
            fig.suptitle(titulo + " (celdas de 0,25 m)")
            ruta = self.carpeta / nombre_png
            fig.savefig(ruta)
            plt.close(fig)
            rutas.append(ruta)
        return rutas

    # 6. Espaciamiento frente a velocidad, con los dos ajustes
    def espaciamiento_velocidad(self, pares: pd.DataFrame, ajustes: dict, k: int) -> Path:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2))
        hb = a1.hexbin(pares["s_k_m"], pares["v_m_s"], gridsize=70, bins="log", cmap="Greys",
                       extent=(0.3, 4.0, 0, 2.3), mincnt=1)
        fig.colorbar(hb, ax=a1, label="Observaciones (escala log)")
        s = np.linspace(pares["s_k_m"].quantile(0.001), 4.0, 300)
        estilos = {"lineal": ("tab:blue", "--"), "weidmann": ("tab:red", "-")}
        for nombre, aj in ajustes.items():
            c, ls = estilos.get(nombre, ("k", "-"))
            a1.plot(s, aj.predecir(s), color=c, ls=ls, lw=2.2, label=f"Ajuste {nombre}")
            a2.plot(s, aj.predecir(s), color=c, ls=ls, lw=2.2, label=f"Ajuste {nombre}")
        a1.set(title=f"Observaciones individuales (n = {len(pares):,})".replace(",", "."),
               xlabel=f"Espaciamiento medio a {k} vecinos s̄ [m]", ylabel="Rapidez [m/s]", xlim=(0.3, 4.0), ylim=(0, 2.3))
        a1.legend(loc="lower right")
        for c, (nombre, g) in zip(self._colores(pares["experimento"].nunique()),
                                  pares.groupby("experimento", observed=True)):
            cortes = np.quantile(g["s_k_m"], np.linspace(0, 1, 11))
            grupo = np.clip(np.searchsorted(cortes, g["s_k_m"], side="right") - 1, 0, 9)
            med = g.groupby(grupo).agg(s=("s_k_m", "median"), v=("v_m_s", "mean"), e=("v_m_s", "std"))
            a2.errorbar(med["s"], med["v"], yerr=med["e"], fmt="o", ms=3.5, color=c, alpha=0.85,
                        elinewidth=0.6, label=_etiqueta(nombre))
        a2.set(title="Medias por deciles de s̄ en cada experimento (barras: ±1 desv. estándar)",
               xlabel=f"Espaciamiento medio a {k} vecinos s̄ [m]", ylabel="Rapidez [m/s]", xlim=(0.3, 4.0), ylim=(0, 2.3))
        a2.legend(ncol=2, fontsize=7, loc="lower right")
        fig.suptitle("Relación espaciamiento local - velocidad y modelos ajustados")
        return self._guardar(fig, "06_espaciamiento_vs_velocidad.png")

    # 7. Residuos
    def residuos(self, pares: pd.DataFrame, ajustes: dict, residuos_bins: dict[str, pd.DataFrame], k: int) -> Path:
        fig, axes = plt.subplots(1, len(ajustes), figsize=(13, 4.8), sharey=True)
        idx = self.rng.choice(len(pares), size=min(40000, len(pares)), replace=False)
        sub = pares.iloc[idx]
        for ax, (nombre, aj) in zip(np.atleast_1d(axes), ajustes.items()):
            e = sub["v_m_s"] - aj.predecir(sub["s_k_m"])
            ax.scatter(sub["s_k_m"], e, s=1, alpha=0.08, color="0.3", rasterized=True)
            b = residuos_bins[nombre]
            ax.errorbar(b["s_centro_m"], b["residuo_medio"], yerr=b["residuo_desv"], fmt="o-", color="tab:red",
                        ms=4, lw=1.4, capsize=2, label="Media ± desv. por intervalo")
            ax.axhline(0, color="k", lw=1)
            ax.set(title=f"Modelo {nombre}", xlabel=f"Espaciamiento medio a {k} vecinos s̄ [m]",
                   xlim=(0.3, 4.0), ylim=(-1.2, 1.2))
            ax.legend(loc="lower right", fontsize=7)
        np.atleast_1d(axes)[0].set_ylabel("Residuo e = v - v̂ [m/s]")
        fig.suptitle("Residuos frente al espaciamiento (muestra de 40.000 puntos)")
        return self._guardar(fig, "07_residuos_modelos.png")

    # 8. Flujo y densidad
    def flujo_densidad(self, serie: pd.DataFrame, ventanas: pd.DataFrame, resumen: pd.DataFrame) -> Path:
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
        colores = self._colores(serie["experimento"].nunique())
        est = serie[serie["estado_estacionario"] & (serie["N"] > 0)]
        for c, (nombre, g) in zip(colores, est.groupby("experimento", observed=True)):
            m = g.sample(min(400, len(g)), random_state=0)
            axes[0].scatter(m["rho_1_m2"], m["q_1_m_s"], s=4, alpha=0.4, color=c, label=_etiqueta(nombre))
            w = ventanas[(ventanas["experimento"] == nombre) & (ventanas["estacionario"] >= 0.5)]
            axes[1].plot(w["t_ini_s"] + 5, w["J_por_ancho_1_m_s"], "o-", ms=3, color=c, label=_etiqueta(nombre))
        axes[0].set(title="Flujo específico q = ρ·v (estado estacionario)", xlabel="Densidad ρ [peatones/m²]",
                    ylabel="q [peatones/(m·s)]")
        axes[0].legend(ncol=2, fontsize=7, markerscale=3)
        axes[1].set(title="Flujo de cruce por ancho J/b en ventanas de 10 s", xlabel="Tiempo [s]",
                    ylabel="J/b [peatones/(m·s)]")
        lim = max(resumen["J_por_ancho_1_m_s"].max(), resumen["q_rho_v_1_m_s"].max()) * 1.1
        axes[2].plot([0, lim], [0, lim], "k--", lw=1, label="Igualdad")
        for c, (_, r) in zip(colores, resumen.iterrows()):
            axes[2].scatter(r["J_por_ancho_1_m_s"], r["q_rho_v_1_m_s"], s=45, color=c, edgecolor="k", zorder=3)
            axes[2].annotate(_etiqueta(r["experimento"])[-2:], (r["J_por_ancho_1_m_s"], r["q_rho_v_1_m_s"]),
                             xytext=(4, -9), textcoords="offset points", fontsize=7)
        axes[2].set(title="Flujo medido por cruces vs ρ·v (medias estacionarias)", xlabel="J/b [peatones/(m·s)]",
                    ylabel="ρ·v [peatones/(m·s)]", xlim=(0, lim), ylim=(0, lim))
        axes[2].legend(fontsize=7)
        fig.suptitle("Comportamiento colectivo: densidad, velocidad y flujo")
        return self._guardar(fig, "08_flujo_densidad.png")

    # Extra: comparación de implementaciones
    def benchmark(self, tabla: pd.DataFrame) -> Path:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
        t = tabla.sort_values("n_observaciones")
        a1.plot(t["n_observaciones"], t["t_lab1_mediana_s"], "o-", label="Lab 1 (bucles, map/filter)")
        a1.plot(t["n_observaciones"], t["t_numpy_mediana_s"], "s-", label="Lab 2 (NumPy vectorizado)")
        a1.set(xscale="log", yscale="log", xlabel="Observaciones del experimento",
               ylabel="Tiempo [s] (mediana de repeticiones)", title="Tiempo de cálculo de la rapidez por tramo")
        a1.legend()
        a2.bar([_etiqueta(e) for e in t["experimento"]], t["aceleracion_x"], color="tab:green")
        a2.set(ylabel="Veces más rápido (Lab 1 / NumPy)", title="Aceleración obtenida")
        a2.tick_params(axis="x", rotation=45)
        return self._guardar(fig, "09_benchmark_vectorizacion.png")