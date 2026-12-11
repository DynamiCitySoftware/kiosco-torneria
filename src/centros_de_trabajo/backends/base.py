# Ruta: src/centros_de_trabajo/backends/base.py en PC LAB - reemplazar TODO el archivo
from dataclasses import dataclass
from typing import Protocol

from centros_de_trabajo.core.ordenes import Orden, OrdenDeTrabajo
from centros_de_trabajo.core.manufactura import OrdenDeManufactura


@dataclass(frozen=True)
class Resultado:
    ok: bool
    mensaje: str


class Backend(Protocol):
    def listar_ordenes(self) -> list[OrdenDeTrabajo]: ...
    def enviar(self, orden: Orden, wo_id: int | None = None) -> Resultado: ...
    def listar_mos(self) -> list[OrdenDeManufactura]: ...
    def listar_wos_de_mo(self, mo_id: int) -> list[OrdenDeTrabajo]: ...