# Ruta: src/kiosco_torneria/estaciones/registro.py en PC LAB
from __future__ import annotations

from kiosco_torneria.estaciones.plato.modelo_programa import ProgramaG
from kiosco_torneria.estaciones.horno.modelo_programa import ProgramaCurvaTemperatura


TIPO_PROGRAMA_G = "programa_g"
TIPO_PROGRAMA_CURVA = "programa_curva_temperatura"
TIPO_PROGRAMA_NINGUNO = "ninguno"

# VALOR GENERICO de claves: son workcenter_nombre exacto de Odoo.
# Ej real: "Plato", "Horno Microondas".
TIPO_POR_WORKCENTER: dict[str, str] = {
    "Plato": TIPO_PROGRAMA_G,
    "Horno Microondas": TIPO_PROGRAMA_CURVA,
}

CLASE_POR_TIPO: dict[str, type] = {
    TIPO_PROGRAMA_G: ProgramaG,
    TIPO_PROGRAMA_CURVA: ProgramaCurvaTemperatura,
}

EXTENSION_POR_TIPO: dict[str, set[str]] = {
    TIPO_PROGRAMA_G: {".nc", ".tap"},
    TIPO_PROGRAMA_CURVA: {".curva"},
}


def tipo_programa_para(workcenter_nombre: str) -> str:
    return TIPO_POR_WORKCENTER.get(workcenter_nombre, TIPO_PROGRAMA_NINGUNO)