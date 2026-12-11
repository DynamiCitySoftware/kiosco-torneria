# Ruta: tests/test_manufactura.py en PC LAB - archivo nuevo completo
from centros_de_trabajo.core.manufactura import (
    WS_MANUAL_NOMBRE,
    agrupar_wos_en_mo,
    es_automatizada,
)
from centros_de_trabajo.core.ordenes import OrdenDeTrabajo


def _wo(wo_id: int, centro: str) -> OrdenDeTrabajo:
    return OrdenDeTrabajo(
        id_odoo=wo_id,
        operacion_nombre="op",
        estado_odoo="ready",
        workcenter_nombre=centro,
        usuario_es_responsable=False,
        existe_cronometro_para_usuario=False,
        duracion_minutos=0.0,
    )


def test_distinguir_automatizada_de_manual():
    assert es_automatizada(_wo(1, "Plato")) is True
    assert es_automatizada(_wo(2, WS_MANUAL_NOMBRE)) is False


def test_mo_agrupa_solo_sus_wos():
    wo1 = _wo(11, "Plato")
    wo2 = _wo(12, WS_MANUAL_NOMBRE)
    wo_otra_mo = _wo(13, "Plato")
    mapa = {11: 5, 12: 5, 13: 9}

    mo = agrupar_wos_en_mo(5, "WH/MO/00005", "confirmed", [wo1, wo2, wo_otra_mo], mapa)

    assert mo.id_odoo == 5
    assert [wo.id_odoo for wo in mo.wos] == [11, 12]
    assert [wo.id_odoo for wo in mo.wos_automatizadas()] == [11]
    assert [wo.id_odoo for wo in mo.wos_manuales()] == [12]