# Ruta: src/centros_de_trabajo/core/manufactura.py en PC LAB - archivo nuevo completo
from __future__ import annotations

from dataclasses import dataclass, field

from centros_de_trabajo.core.ordenes import OrdenDeTrabajo


# VALOR REAL para tu taller: la WO manual siempre cuelga de este centro.
WS_MANUAL_NOMBRE = "WS DE TRABAJO MANUAL"


@dataclass(frozen=True)
class OrdenDeManufactura:
    id_odoo: int
    nombre: str  # ej MO "WH/MO/00001", viene de mrp.production['name']
    estado_odoo: str  # ej "confirmed", "progress", "done", "cancel"
    produccion_id: int  # mismo que id_odoo, se guarda para agrupar WO por production_id
    wos: tuple[OrdenDeTrabajo, ...] = field(default_factory=tuple)

    def wos_automatizadas(self) -> tuple[OrdenDeTrabajo, ...]:
        return tuple(wo for wo in self.wos if es_automatizada(wo))

    def wos_manuales(self) -> tuple[OrdenDeTrabajo, ...]:
        return tuple(wo for wo in self.wos if not es_automatizada(wo))


def es_automatizada(wo: OrdenDeTrabajo) -> bool:
    """Una WO es manual solo si cuelga del WS DE TRABAJO MANUAL."""
    return wo.workcenter_nombre != WS_MANUAL_NOMBRE


def agrupar_wos_en_mo(
    mo_id: int,
    mo_nombre: str,
    mo_estado: str,
    todas_las_wos: list[OrdenDeTrabajo],
    produccion_por_wo: dict[int, int],
) -> OrdenDeManufactura:
    """Arma MO1 con sus WO1/WO2 filtrando por production_id.

    produccion_por_wo es VALOR GENERICO, ej {11: 5, 12: 5} donde
    clave = wo.id_odoo, valor = production_id de mrp.workorder.
    Se pasa por parámetro porque OrdenDeTrabajo actual no guarda production_id.
    """
    wos_de_la_mo = tuple(
        wo for wo in todas_las_wos if produccion_por_wo.get(wo.id_odoo) == mo_id
    )
    return OrdenDeManufactura(
        id_odoo=mo_id,
        nombre=mo_nombre,
        estado_odoo=mo_estado,
        produccion_id=mo_id,
        wos=wos_de_la_mo,
    )