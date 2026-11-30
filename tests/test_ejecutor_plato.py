# Ruta: tests/test_ejecutor_plato.py
from centros_de_trabajo.estaciones.plato.ejecutor_plato import ejecutar_programa
from centros_de_trabajo.estaciones.plato.modelo_programa import ProgramaG


PROGRAMA_VALIDO = """\
G21
G90
F60
G0 X0 Y0
G1 X10 Y0 ; movimiento de prueba
"""


def test_ejecuta_todas_las_lineas_validas_en_orden():
    programa = ProgramaG.desde_texto("prueba.nc", PROGRAMA_VALIDO)
    recibidas: list[str] = []

    resultado = ejecutar_programa(programa, lambda linea: recibidas.append(linea) is None)

    assert resultado.ok is True
    assert resultado.lineas_enviadas == 5
    assert recibidas == [
        "G21",
        "G90",
        "F60",
        "G0 X0 Y0",
        "G1 X10 Y0",
    ]


def test_programa_invalido_no_envia_ninguna_linea():
    programa = ProgramaG.desde_texto(
        "invalido.nc",
        "G21\nG90\nM3\nG1 X10\n",
    )
    recibidas: list[str] = []

    resultado = ejecutar_programa(
        programa,
        lambda linea: recibidas.append(linea) is None,
    )

    assert resultado.ok is False
    assert resultado.lineas_enviadas == 0
    assert recibidas == []


def test_deja_de_enviar_si_el_controlador_rechaza_una_linea():
    programa = ProgramaG.desde_texto("prueba.nc", PROGRAMA_VALIDO)
    recibidas: list[str] = []

    def rechazar_tercera(linea: str) -> bool:
        recibidas.append(linea)
        return len(recibidas) < 3

    resultado = ejecutar_programa(programa, rechazar_tercera)

    assert resultado.ok is False
    assert resultado.lineas_enviadas == 2
    assert resultado.linea_fallida == 3
    assert recibidas == ["G21", "G90", "F60"]


def test_ignora_lineas_vacias_y_comentarios():
    programa = ProgramaG.desde_texto(
        "comentarios.nc",
        "; comentario\n\nG21 (unidades mm)\nG90\nF60\nG0 X0 Y0\n",
    )
    recibidas: list[str] = []

    resultado = ejecutar_programa(
        programa,
        lambda linea: recibidas.append(linea) is None,
    )

    assert resultado.ok is True
    assert recibidas == ["G21", "G90", "F60", "G0 X0 Y0"]


def test_programa_solo_con_comentarios_no_se_considera_ejecutable():
    programa = ProgramaG.desde_texto("vacio.nc", "; sin movimientos\n\n")
    recibidas: list[str] = []

    resultado = ejecutar_programa(
        programa,
        lambda linea: recibidas.append(linea) is None,
    )

    assert resultado.ok is False
    assert resultado.lineas_enviadas == 0
    assert recibidas == []