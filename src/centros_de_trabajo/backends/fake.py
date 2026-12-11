# Ruta: src/centros_de_trabajo/backends/fake.py en PC LAB - reemplazar TODO el archivo
from centros_de_trabajo.backends.base import Resultado
from centros_de_trabajo.core.manufactura import OrdenDeManufactura, agrupar_wos_en_mo
from centros_de_trabajo.core.ordenes import Orden, OrdenDeTrabajo


class FakeBackend:
    """Backend en memoria para probar la app sin red ni Odoo."""

    def __init__(
        self,
        ordenes: list[OrdenDeTrabajo] | None = None,
        produccion_por_wo: dict[int, int] | None = None,
        mos: list[tuple[int, str, str]] | None = None,
    ) -> None:
        # produccion_por_wo es VALOR GENERICO, ej {11: 5, 12: 5} donde clave=wo.id_odoo, valor=production_id.
        # mos es VALOR GENERICO, ej [(5, "WH/MO/00005", "confirmed")].
        ordenes_iniciales = ordenes if ordenes is not None else []
        self._ordenes: dict[int, OrdenDeTrabajo] = {
            o.id_odoo: o for o in ordenes_iniciales
        }
        if len(self._ordenes) != len(ordenes_iniciales):
            raise ValueError("Las órdenes de prueba deben tener id_odoo único.")
        self.enviadas: list[tuple[Orden, int]] = []
        self._produccion_por_wo: dict[int, int] = dict(produccion_por_wo or {})
        self._mos: list[tuple[int, str, str]] = list(mos or [])

    def listar_ordenes(self) -> list[OrdenDeTrabajo]:
        return [self._ordenes[k] for k in sorted(self._ordenes)]

    def enviar(self, orden: Orden, id_orden: int) -> Resultado:
        actual = self._ordenes.get(id_orden)
        if actual is None:
            return Resultado(False, f"No existe la WO {id_orden} en el FakeBackend.")
        self.enviadas.append((orden, id_orden))
        return Resultado(True, f"{orden.value} aplicada ({id_orden})")

    def listar_mos(self) -> list[OrdenDeManufactura]:
        todas = self.listar_ordenes()
        return [
            agrupar_wos_en_mo(mo_id, mo_nombre, mo_estado, todas, self._produccion_por_wo)
            for mo_id, mo_nombre, mo_estado in self._mos
        ]

    def listar_wos_de_mo(self, mo_id: int) -> list[OrdenDeTrabajo]:
        return [wo for wo in self.listar_ordenes() if self._produccion_por_wo.get(wo.id_odoo) == mo_id]