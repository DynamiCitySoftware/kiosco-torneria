# Ruta: tests/test_diario.py en PC LAB
from centros_de_trabajo.diario.diario import DiarioKiosco, ProgresoWO

def test_guardar_cargar_limpiar(tmp_path):
    diario = DiarioKiosco(tmp_path / "diario.json")
    assert diario.cargar(11) is None
    diario.guardar(ProgresoWO(mo_id=5, wo_id=11, programa_nombre="engranaje-01.nc", lineas_confirmadas=3, puerto="VALOR GENERICO, ej /dev/serial/by-path/pci-0000:00:10.0-usb-0:2:1.0-port0", link_plano="VALOR GENERICO, ej https://drive.google.com/file/d/ABC123/view"))
    previo = diario.cargar(11)
    assert previo is not None
    assert previo.programa_nombre == "engranaje-01.nc"
    assert previo.lineas_confirmadas == 3
    diario.limpiar(11)
    assert diario.cargar(11) is None