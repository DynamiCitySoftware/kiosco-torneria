# Ruta: tests/test_controlador_wo.py
from kiosco_torneria.backends.fake import FakeBackend
from kiosco_torneria.core.controlador_wo import ControladorWO
from kiosco_torneria.core.ordenes import Orden, OrdenDeTrabajo
from kiosco_torneria.diario.diario import DiarioKiosco


def _backend_con_wo11() -> FakeBackend:
    wo1 = OrdenDeTrabajo(
        id_odoo=11,
        operacion_nombre="corte plato",
        estado_odoo="ready",
        workcenter_nombre="Plato",
        usuario_es_responsable=False,
        existe_cronometro_para_usuario=False,
        duracion_minutos=0.0,
    )
    return FakeBackend([wo1], {11: 5}, [(5, "WH/MO/00005", "confirmed")])


def test_iniciar_guarda_diario_en_cero(tmp_path):
    backend = _backend_con_wo11()
    diario = DiarioKiosco(tmp_path / "diario.json")
    ctrl = ControladorWO(backend, diario, wo_id=11, mo_id=5)
    # "plato_01_1.nc" es VALOR GENERICO, hay que usar un nombre real de programa.
    # "/dev/serial/by-path/ejemplo" es VALOR GENERICO, hay que pasar la ruta real o None.
    ctrl.al_iniciar("plato_01_1.nc", "/dev/serial/by-path/ejemplo")
    previo = diario.cargar(11)
    assert previo is not None
    assert previo.lineas_confirmadas == 0
    assert (Orden.INICIAR, 11) in backend.enviadas


def test_terminar_ok_limpia_diario(tmp_path):
    backend = _backend_con_wo11()
    diario = DiarioKiosco(tmp_path / "diario.json")
    ctrl = ControladorWO(backend, diario, wo_id=11, mo_id=5)
    ctrl.al_iniciar("plato_01_1.nc", None)
    ctrl.al_guardar_progreso("plato_01_1.nc", 7, None)
    assert diario.cargar(11) is not None
    ctrl.al_terminar_ok()
    assert diario.cargar(11) is None
    assert (Orden.TERMINAR, 11) in backend.enviadas