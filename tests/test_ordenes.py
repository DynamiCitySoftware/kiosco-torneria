from kiosco_torneria.core.ordenes import OrdenDeTrabajo


def test_desde_odoo_mapea_workcenter_y_cronometro():
    registro_odoo = {
        "id": 42,
        "name": "diividir",
        "state": "progress",
        "workcenter_id": [7, "Plato"],
        "working_user_ids": [18],
        "duration": 1.5,
    }
    ot = OrdenDeTrabajo.desde_odoo(registro_odoo, uid_actual=18)
    assert ot.id_odoo == 42
    assert ot.operacion_nombre == "diividir"
    assert ot.estado_odoo == "progress"
    assert ot.workcenter_nombre == "Plato"
    assert ot.existe_cronometro_para_usuario is True
    assert ot.duracion_minutos == 1.5


def test_desde_odoo_sin_cronometro():
    registro_odoo = {
        "id": 43,
        "name": "diividir",
        "state": "ready",
        "workcenter_id": [7, "Plato"],
        "working_user_ids": [],
        "duration": 0.0,
    }
    ot = OrdenDeTrabajo.desde_odoo(registro_odoo, uid_actual=18)
    assert ot.existe_cronometro_para_usuario is False


def test_tipo_programa_requerido_por_workcenter():
    # VALOR GENERICO: los nombres son workcenter_nombre exacto de Odoo.
    # Ejemplo real en tu taller: "Plato" y "Horno Microondas".
    wo_plato = OrdenDeTrabajo(11, "op", "ready", "Plato", False, False, 0.0)
    wo_horno = OrdenDeTrabajo(12, "op", "ready", "Horno Microondas", False, False, 0.0)
    wo_manual = OrdenDeTrabajo(13, "op", "ready", "WS DE TRABAJO MANUAL", False, False, 0.0)
    assert wo_plato.tipo_programa_requerido == "programa_g"
    assert wo_plato.requiere_programa is True
    assert wo_horno.tipo_programa_requerido == "programa_curva_temperatura"
    assert wo_horno.requiere_programa is True
    assert wo_manual.tipo_programa_requerido == "ninguno"
    assert wo_manual.requiere_programa is False