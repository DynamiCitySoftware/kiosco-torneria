# Ruta: tests/test_manufactura.py
from kiosco_torneria.core.manufactura import agrupar_wos_en_mo
from kiosco_torneria.core.ordenes import OrdenDeTrabajo


def _wo(wo_id: int, centro: str) -> OrdenDeTrabajo:
    # centro es VALOR GENERICO, ej "Plato", "Horno Microondas" o "WS DE TRABAJO MANUAL"
    return OrdenDeTrabajo(
        id_odoo=wo_id,
        operacion_nombre="op",
        estado_odoo="ready",
        workcenter_nombre=centro,
        usuario_es_responsable=False,
        existe_cronometro_para_usuario=False,
        duracion_minutos=0.0,
    )


def test_mo_agrupa_solo_sus_wos():
    wo1 = _wo(11, "Plato")
    wo2 = _wo(12, "WS DE TRABAJO MANUAL")
    wo_otra_mo = _wo(13, "Plato")
    mapa = {11: 5, 12: 5, 13: 9}
    mo = agrupar_wos_en_mo(5, "WH/MO/00005", "confirmed", [wo1, wo2, wo_otra_mo], mapa)
    assert mo.id_odoo == 5
    assert [wo.id_odoo for wo in mo.wos] == [11, 12]


def test_requiere_programa_manda():
    assert _wo(1, "Plato").requiere_programa is True
    assert _wo(2, "Horno Microondas").requiere_programa is True
    assert _wo(3, "WS DE TRABAJO MANUAL").requiere_programa is False
    assert _wo(4, "Torno Grande").requiere_programa is False