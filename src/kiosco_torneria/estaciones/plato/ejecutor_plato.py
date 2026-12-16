# Ruta: src/centros_de_trabajo/estaciones/plato/ejecutor_plato.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from centros_de_trabajo.estaciones.plato.modelo_programa import ProgramaG


EnviarLinea = Callable[[str], bool]


@dataclass(frozen=True)
class ResultadoEjecucion:
    ok: bool
    lineas_enviadas: int
    linea_fallida: int | None
    mensaje: str


def _quitar_comentarios(linea: str) -> str:
    """Quita comentarios ';' y '(...)', siguiendo la convención del modelo actual."""
    sin_puntoycoma = linea.split(";", maxsplit=1)[0]
    resultado: list[str] = []
    dentro_comentario = False

    for caracter in sin_puntoycoma:
        if caracter == "(":
            dentro_comentario = True
            continue
        if caracter == ")":
            dentro_comentario = False
            continue
        if not dentro_comentario:
            resultado.append(caracter)

    return "".join(resultado).strip()


def ejecutar_programa(programa: ProgramaG, enviar_linea: EnviarLinea) -> ResultadoEjecucion:
    """
    Revalida el programa y envía cada línea no vacía en orden.

    enviar_linea debe devolver True cuando recibe el ACK esperado y False
    ante error, alarma, timeout o desconexión.
    """
    errores = programa.validar_para_plato()
    if errores:
        primero = errores[0]
        return ResultadoEjecucion(
            ok=False,
            lineas_enviadas=0,
            linea_fallida=primero.linea_nro,
            mensaje=f"Programa inválido en línea {primero.linea_nro}: {primero.motivo}",
        )

    lineas: list[tuple[int, str]] = []
    for numero, linea_original in enumerate(programa.lineas, start=1):
        linea = _quitar_comentarios(linea_original)
        if linea:
            lineas.append((numero, linea))

    if not lineas:
        return ResultadoEjecucion(
            ok=False,
            lineas_enviadas=0,
            linea_fallida=None,
            mensaje="El programa no contiene instrucciones ejecutables",
        )

    enviadas = 0
    for numero, linea in lineas:
        try:
            respuesta_ok = enviar_linea(linea)
        except Exception as error:
            return ResultadoEjecucion(
                ok=False,
                lineas_enviadas=enviadas,
                linea_fallida=numero,
                mensaje=f"Excepción enviando línea {numero}: {error}",
            )

        if not respuesta_ok:
            return ResultadoEjecucion(
                ok=False,
                lineas_enviadas=enviadas,
                linea_fallida=numero,
                mensaje=f"El controlador rechazó o no confirmó la línea {numero}: {linea}",
            )

        enviadas += 1

    return ResultadoEjecucion(
        ok=True,
        lineas_enviadas=enviadas,
        linea_fallida=None,
        mensaje=f"Ejecución enviada: {enviadas} líneas confirmadas",
    )