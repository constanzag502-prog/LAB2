"""Etapa 11 (Lab 2): ajuste, evaluación y validación de los modelos lineal y de Weidmann."""

import pandas as pd

from analisis.modelos import (AjustadorModelos, EvaluadorModelos, ModeloLineal,
                              ModeloWeidmann, ValidadorModelos)
from models.resultado_analisis import ResultadoAnalisis
from pipeline.contexto import ContextoPipeline
from pipeline.etapa import EtapaPipeline


class ModeladoMatematico(EtapaPipeline[ResultadoAnalisis, ResultadoAnalisis]):

    @property
    def nombre(self) -> str:
        return "[Lab 2] Modelado matemático (SciPy)"

    def ejecutar(self, resultado: ResultadoAnalisis, contexto: ContextoPipeline) -> ResultadoAnalisis:
        pares = resultado.tablas["pares_espaciamiento_velocidad"]
        modelos = [ModeloLineal(), ModeloWeidmann()]
        ajustador, evaluador = AjustadorModelos(), EvaluadorModelos()
        s, v = pares["s_k_m"].to_numpy(), pares["v_m_s"].to_numpy()

        # 1) Ajuste con todos los datos: parámetros, errores estándar, IC95, métricas y residuos
        ajustes, parametros, metricas, residuos_bins = {}, [], [], {}
        predicciones = pares[["experimento", "id", "frame", "s_k_m", "v_m_s"]].copy()
        for m in modelos:
            aj = ajustador.ajustar(m, s, v)
            ajustes[m.nombre] = aj
            parametros.append(aj.tabla_parametros().assign(ajuste="todos los experimentos"))
            v_hat = aj.predecir(s)
            metricas.append({"modelo": m.nombre, "datos": "todos (ajuste)", **evaluador.metricas(v, v_hat)})
            predicciones[f"v_pred_{m.nombre}"] = v_hat
            predicciones[f"residuo_{m.nombre}"] = v - v_hat
            residuos_bins[m.nombre] = evaluador.residuos_por_tramos(s, v - v_hat)
            if not aj.convergio:
                print(f"  [AVISO] El modelo {m.nombre} no convergió: {aj.mensaje}")

        # 2) Ajuste por experimento (para comparar condiciones). En un experimento el rango de s̄ es
        #    estrecho y el modelo de 3 parámetros puede quedar mal condicionado: se informa igual.
        por_exp = []
        for nombre, g in pares.groupby("experimento", observed=True):
            for m in modelos:
                aj = ajustador.ajustar(m, g["s_k_m"], g["v_m_s"])
                fila = {"experimento": nombre, "modelo": m.nombre, "convergio": aj.convergio,
                        **evaluador.metricas(g["v_m_s"], aj.predecir(g["s_k_m"]))}
                se = aj.errores_estandar()
                for p, val, e in zip(m.parametros, aj.parametros, se):
                    fila[p] = val
                    fila[f"SE_{p}"] = e
                fila["parametros_en_limite"] = ",".join(aj.en_limite)
                por_exp.append(fila)

        # 3) Validación con datos no usados en el ajuste
        validador = ValidadorModelos(ajustador, evaluador)
        val_exp, ajustes_val = validador.por_experimentos(pares, modelos, contexto.experimentos_validacion)
        val_tmp = validador.por_bloques_temporales(pares, modelos, contexto.fraccion_ajuste_temporal)
        for nombre, aj in ajustes_val.items():
            parametros.append(aj.tabla_parametros().assign(ajuste="solo experimentos de ajuste"))

        residuos = pd.concat([b.assign(modelo=n) for n, b in residuos_bins.items()], ignore_index=True)
        resultado.tablas["modelos_parametros"] = pd.concat(parametros, ignore_index=True)
        resultado.tablas["modelos_metricas"] = pd.DataFrame(metricas)
        resultado.tablas["modelos_por_experimento"] = pd.DataFrame(por_exp)
        resultado.tablas["modelos_validacion"] = pd.concat([val_exp, val_tmp], ignore_index=True)
        resultado.tablas["modelos_residuos_por_tramo"] = residuos
        resultado.tablas["modelos_predicciones"] = predicciones
        resultado.extras["ajustes"] = ajustes
        resultado.extras["residuos_bins"] = residuos_bins

        for f in metricas:
            print(f"  [OK] {f['modelo']:9s} RMSE = {f['RMSE']:.4f} m/s, R² = {f['R2']:.3f}")
        ev = val_exp[val_exp["conjunto"] == "evaluacion"]
        for _, f in ev.iterrows():
            print(f"  [Validación] {f['modelo']:9s} RMSE en experimentos reservados = {f['RMSE']:.4f} m/s")
        return resultado

