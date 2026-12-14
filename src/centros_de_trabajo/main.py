# Ruta: src/centros_de_trabajo/main.py en PC LAB - reemplazar TODO el archivo
import os
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication

from centros_de_trabajo.backends.base import Backend
from centros_de_trabajo.backends.fake import FakeBackend
from centros_de_trabajo.backends.odoo import OdooBackend
from centros_de_trabajo.config import Config
from centros_de_trabajo.core.manufactura import WS_MANUAL_NOMBRE
from centros_de_trabajo.core.ordenes import OrdenDeTrabajo
from centros_de_trabajo.diario.diario import DiarioKiosco
from centros_de_trabajo.ui.pantalla_mo import VentanaMO


def _fake_con_mo1() -> FakeBackend:
    # VALOR GENERICO demo, ej MO1=5 con WO1=11 en Plato y WO2=12 manual.
    wo1 = OrdenDeTrabajo(
        id_odoo=11,
        operacion_nombre="corte plato",
        estado_odoo="ready",
        workcenter_nombre="Plato",
        usuario_es_responsable=False,
        existe_cronometro_para_usuario=False,
        duracion_minutos=0.0,
    )
    wo2 = OrdenDeTrabajo(
        id_odoo=12,
        operacion_nombre="ensamblado",
        estado_odoo="ready",
        workcenter_nombre=WS_MANUAL_NOMBRE,
        usuario_es_responsable=False,
        existe_cronometro_para_usuario=False,
        duracion_minutos=0.0,
    )
    return FakeBackend(
        ordenes=[wo1, wo2],
        produccion_por_wo={11: 5, 12: 5},
        mos=[(5, "WH/MO/00005", "confirmed")],
    )


def construir_backend_desde_config(config: Config) -> Backend:
    if config.backend == "odoo":
        return OdooBackend(url=config.odoo_url, db=config.odoo_db, user=config.odoo_user, key_file=config.odoo_key_file)
    return _fake_con_mo1()


def construir_diario() -> DiarioKiosco:
    # VALOR GENERICO de ruta: variable de entorno DIARIO_PATH si existe, si no ruta fija.
    # Ej real: /var/lib/kiosco/diario.json. Ej test: /tmp/kiosco_diario.json.
    ruta_txt = os.environ.get("DIARIO_PATH", "/var/lib/kiosco/diario.json")
    return DiarioKiosco(Path(ruta_txt))


def main() -> None:
    config = Config.desde_entorno()
    backend_a_usar = construir_backend_desde_config(config)
    diario = construir_diario()
    app = QApplication(sys.argv)
    ventana = VentanaMO(backend_a_usar, diario=diario)
    if not config.kiosco:
        ventana.showNormal()
    else:
        ventana.showFullScreen()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()