"""Coordinación secuencial de etapas de procesamiento."""

import time
from typing import Any

from .contexto import ContextoPipeline
from .etapa import EtapaPipeline

#Orquestador: ejecuta las etapas en orden, pasando el resultado de una a la siguiente
class Pipeline:
    """Ejecuta una colección de etapas sobre un contexto compartido."""


    # Guarda la lista de etapas a ejecutar 
    def __init__(self, etapas: list[EtapaPipeline[Any, Any]]) -> None:
        self._etapas = list(etapas)

    # Recorre las etapas, muestra el avance y se detiene si alguna no está implementada 
    def ejecutar(self, contexto: ContextoPipeline) -> bool:
        """Pasa cada resultado a la etapa siguiente y se detiene ante una etapa pendiente."""
        resultado: Any = None
        for numero, etapa in enumerate(self._etapas, start=1):
            # Usa el nombre legible de la etapa si lo define, si no el de la clase
            nombre_etapa = getattr(etapa, "nombre", type(etapa).__name__)
            print(f"Etapa {numero}/{len(self._etapas)}: {nombre_etapa}")
            try:
                inicio = time.perf_counter()
                resultado = etapa.ejecutar(resultado, contexto)
                print(f"  ({time.perf_counter() - inicio:.1f} s)")
            except NotImplementedError as error:
                detalle = str(error) or "Etapa pendiente de implementación"
                print(f"Pipeline detenido en {nombre_etapa}: {detalle}.")
                return False
        return True