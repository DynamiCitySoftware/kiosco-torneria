# Ruta: tests/test_pantalla_mo.py en PC LAB - archivo nuevo completo
from centros_de_trabajo.backends.fake import FakeBackend
from centros_de_trabajo.core.manufactura import WS_MANUAL_NOMBRE
from centros_de_trabajo.core.ordenes import OrdenDeTrabajo
from centros_de_trabajo.ui.pantalla_mo import clasificar_wos


def test_mo1_con_auto_y_manual():
    wo1 = OrdenDeTrabajo(11, "corte plato", "ready", "Plato", False, False, 0.0)
    wo2 = OrdenDeTrabajo(12, "ensamblado", "ready", WS_MANUAL_NOMBRE, False, False, 0.0)
    backend = FakeBackend([wo1, wo2], {11: 5, 12: 5}, [(5, "WH/MO/00005", "confirmed")])

    mos = backend.listar_mos()
    assert len(mos) == 1
    assert mos[0].id_odoo == 5
    wos = backend.listar_wos_de_mo(5)
    marcas = dict((wo.id_odoo, marca) for wo, marca in clasificar_wos(wos))
    assert marcas == {11: "AUTO", 12: "MANUAL"}