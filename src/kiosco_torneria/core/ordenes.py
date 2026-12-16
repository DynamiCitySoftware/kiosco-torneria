# Ruta: src/kiosco_torneria/core/ordenes.py en PC LAB - reemplazar TODO el archivo
from dataclasses import dataclass
from enum import Enum

from kiosco_torneria.estaciones.registro import (
    TIPO_PROGRAMA_NINGUNO,
    tipo_programa_para,
)


class Orden(Enum):
    INICIAR = "iniciar"
    TERMINAR = "terminar"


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
        return tipo_programa_para(self.workcenter_nombre)

    @property
    def requiere_programa(self) -> bool:
        return self.tipo_programa_requerido != TIPO_PROGRAMA_NINGUNO