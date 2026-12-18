# Ruta: src/kiosco_torneria/core/manufactura.py
from __future__ import annotations

from dataclasses import dataclass, field

from kiosco_torneria.core.ordenes import OrdenDeTrabajo


@dataclass(frozen=True)
class OrdenDeManufactura:
    id_odoo: int
    nombre: str
    estado_odoo: str
    produccion_id: int
    wos: tuple[OrdenDeTrabajo, ...] = field(default_factory=tuple)


def agrupar_wos_en_mo(
    mo_id: int,
    mo_nombre: str,
    mo_estado: str,
    todas_las_wos: list[OrdenDeTrabajo],
    produccion_por_wo: dict[int, int],
) -> OrdenDeManufactura:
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