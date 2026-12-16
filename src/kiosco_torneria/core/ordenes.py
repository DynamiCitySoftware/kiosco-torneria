from dataclasses import dataclass
from enum import Enum


class Orden(Enum):
    INICIAR = "iniciar"
    TERMINAR = "terminar"


TIPO_PROGRAMA_G = "programa_g"
TIPO_PROGRAMA_CURVA = "programa_curva_temperatura"
TIPO_PROGRAMA_NINGUNO = "ninguno"

# VALOR GENERICO de mapa: clave es workcenter_nombre exacto de Odoo, valor es tipo de programa.
# Ej real: "Plato" -> "programa_g", "Horno Microondas" -> "programa_curva_temperatura".
TIPO_PROGRAMA_POR_WORKCENTER = {
    "Plato": TIPO_PROGRAMA_G,
    "Horno Microondas": TIPO_PROGRAMA_CURVA,
}


@dataclass(frozen=True)
class OrdenDeTrabajo:
    id_odoo: int
    operacion_nombre: str
    estado_odoo: str
    workcenter_nombre: str
    usuario_es_responsable: bool
    existe_cronometro_para_usuario: bool
    duracion_minutos: float

    @classmethod
    def desde_odoo(
        cls,
        registro_odoo: dict,
        uid_actual: int,
        id_responsable_produccion: int | None = None,
    ) -> "OrdenDeTrabajo":
        working_ids = registro_odoo.get("working_user_ids") or []
        return cls(
            id_odoo=registro_odoo["id"],
            operacion_nombre=registro_odoo.get("name") or "",
            estado_odoo=registro_odoo.get("state") or "",
            workcenter_nombre=(registro_odoo.get("workcenter_id") or ["", ""])[1] or "",
            usuario_es_responsable=(
                id_responsable_produccion == uid_actual
                if id_responsable_produccion is not None else False
            ),
            existe_cronometro_para_usuario=uid_actual in working_ids,
            duracion_minutos=float(registro_odoo.get("duration") or 0.0),
        )

    @property
    def tipo_programa_requerido(self) -> str:
        # VALOR GENERICO de retorno: "programa_g" para plato/WEDM, "programa_curva_temperatura" para horno.
        return TIPO_PROGRAMA_POR_WORKCENTER.get(
            self.workcenter_nombre, TIPO_PROGRAMA_NINGUNO
        )

    @property
    def requiere_programa(self) -> bool:
        return self.tipo_programa_requerido != TIPO_PROGRAMA_NINGUNO