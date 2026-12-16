# Ruta: src/kiosco_torneria/backends/base.py en PC LAB
from dataclasses import dataclass
from typing import Protocol

from kiosco_torneria.core.ordenes import Orden, OrdenDeTrabajo
from kiosco_torneria.core.manufactura import OrdenDeManufactura


@dataclass(frozen=True)
class Resultado:
    ok: bool
    mensaje: str


class Backend(Protocol):
    def listar_ordenes(self) -> list[OrdenDeTrabajo]: ...
    def enviar(self, orden: Orden, wo_id: int | None = None) -> Resultado: ...
    def listar_mos(self) -> list[OrdenDeManufactura]: ...
    def listar_wos_de_mo(self, mo_id: int) -> list[OrdenDeTrabajo]: ...