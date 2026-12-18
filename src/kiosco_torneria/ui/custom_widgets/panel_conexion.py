# Ruta: src/kiosco_torneria/ui/custom_widgets/panel_conexion.py en PC LAB
from __future__ import annotations

import time

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


BAUDIOS_POR_DEFECTO = 115200
TIMEOUT_SERIE_SEG = 2.0


class PanelConexion(QWidget):
    """Lista puertos y gestiona toda la serie. La UI no abre ni lee serial."""

    mensaje_consola = pyqtSignal(str)

    def __init__(self, listar_puertos_fn, parent=None) -> None:
        super().__init__(parent)
        # listar_puertos_fn es VALOR GENERICO de inyección.
        # Valor real a pasar: listar_puertos de kiosco_torneria.estaciones.inventario_puertos
        self._listar_puertos_fn = listar_puertos_fn
        self._serie = None
        self.puerto_conectado: str | None = None

        layout = QVBoxLayout(self)
        fila = QHBoxLayout()

        self.combo_firmware = QComboBox()
        self.combo_firmware.addItems(["GRBL"])

        self.combo_puerto = QComboBox()
        self.combo_puerto.setMinimumWidth(320)

        self.combo_baud = QComboBox()
        self.combo_baud.addItems(["115200", "9600"])
        self.combo_baud.setCurrentText(str(BAUDIOS_POR_DEFECTO))

        self.boton_conectar = QPushButton("CONECTAR")
        self.boton_actualizar = QPushButton("ACTUALIZAR PUERTOS")
        self.etiqueta_estado = QLabel("Controller state: DESCONECTADO")

        fila.addWidget(QLabel("Firmware:"))
        fila.addWidget(self.combo_firmware)
        fila.addWidget(QLabel("Port:"))
        fila.addWidget(self.combo_puerto, stretch=1)
        fila.addWidget(QLabel("Baud:"))
        fila.addWidget(self.combo_baud)
        fila.addWidget(self.boton_conectar)
        fila.addWidget(self.boton_actualizar)

        layout.addLayout(fila)
        layout.addWidget(self.etiqueta_estado)

        self.boton_conectar.clicked.connect(self.toggle)
        self.boton_actualizar.clicked.connect(self.recargar_puertos)
        self.recargar_puertos()

    @property
    def serie(self):
        return self._serie

    @property
    def conectado(self) -> bool:
        return self._serie is not None

    def recargar_puertos(self) -> None:
        puerto_preseleccionado = self.combo_puerto.currentData()
        puertos = self._listar_puertos_fn()

        self.combo_puerto.clear()
        fila_preseleccionada = -1

        for puerto in puertos:
            etiqueta = puerto.etiqueta_by_id or "(sin by-id, clon sin serie)"
            ruta = str(puerto.ruta_by_path)
            self.combo_puerto.addItem(
                f"{puerto.nombre_by_path} | {etiqueta}",
                ruta,
            )
            if ruta == puerto_preseleccionado:
                fila_preseleccionada = self.combo_puerto.count() - 1

        if fila_preseleccionada >= 0:
            self.combo_puerto.setCurrentIndex(fila_preseleccionada)

        print(f"[panel_conexion] puertos={len(puertos)}", flush=True)

        if not puertos and not self.conectado:
            self.etiqueta_estado.setText("Controller state: SIN PUERTOS")

    def toggle(self) -> None:
        if self.conectado:
            self.desconectar("toggle desde UI")
            self.mensaje_consola.emit("! desconectado por operario")
            return

        ruta = self.combo_puerto.currentData()
        if not ruta:
            self.etiqueta_estado.setText(
                "Controller state: SIN PUERTO SELECCIONADO"
            )
            return

        try:
            baud = int(self.combo_baud.currentText())
        except ValueError:
            self.etiqueta_estado.setText("Controller state: BAUD INVALIDO")
            return

        try:
            import serial
        except ImportError:
            self.etiqueta_estado.setText("Controller state: FALTA PYSERIAL")
            return

        puerto = None
        try:
            puerto = serial.Serial(
                str(ruta),
                baud,
                timeout=TIMEOUT_SERIE_SEG,
            )

            limite = time.monotonic() + TIMEOUT_SERIE_SEG + 2.0
            welcome = None

            while time.monotonic() < limite:
                raw = puerto.readline()
                if not raw:
                    continue
                texto = raw.decode(errors="replace").strip()
                if texto:
                    welcome = texto
                    break

            if not welcome:
                puerto.close()
                self.puerto_conectado = None
                self.boton_conectar.setText("CONECTAR")
                self.etiqueta_estado.setText("Controller state: NO_DISPONIBLE")
                return

            self._serie = puerto
            self.puerto_conectado = str(ruta)
            self.boton_conectar.setText("DESCONECTAR")
            self.etiqueta_estado.setText(f"Controller state: IDLE | {welcome}")
            self.mensaje_consola.emit(f"< {welcome}")
            print(
                f"[panel_conexion] conectado {ruta} baud={baud} "
                f"welcome={welcome!r}",
                flush=True,
            )

        except Exception as error:
            if puerto is not None:
                try:
                    puerto.close()
                except Exception:
                    pass

            self._serie = None
            self.puerto_conectado = None
            self.boton_conectar.setText("CONECTAR")
            self.etiqueta_estado.setText("Controller state: ERROR APERTURA")
            print(f"[panel_conexion] error abriendo {ruta}: {error}", flush=True)

    def desconectar(self, motivo: str = "desconexión solicitada") -> None:
        try:
            if self._serie is not None:
                self._serie.close()
        except Exception as error:
            print(f"[panel_conexion] error cerrando puerto: {error}", flush=True)
        finally:
            self._serie = None
            self.puerto_conectado = None
            self.boton_conectar.setText("CONECTAR")
            self.etiqueta_estado.setText("Controller state: DESCONECTADO")
            print(f"[panel_conexion] desconectado motivo={motivo}", flush=True)

    def enviar_y_esperar_ok(self, texto: str) -> bool:
        # texto es VALOR GENERICO de comando, ej "$$", "$J=G21G91X1.0F102", "G0 X0 Y0"
        serie = self._serie
        if serie is None:
            self.mensaje_consola.emit("! no hay conexión serie")
            return False
        try:
            serie.write((texto + "\n").encode())
            limite = time.monotonic() + TIMEOUT_SERIE_SEG + 2.0
            while time.monotonic() < limite:
                raw = serie.readline()
                if not raw:
                    continue
                respuesta = raw.decode(errors="replace").rstrip("\r\n")
                if not respuesta:
                    continue
                if respuesta.startswith("<"):
                    self.mensaje_consola.emit(f"< {respuesta}")
                    print(f"[panel_conexion] estado {respuesta!r}", flush=True)
                    continue
                self.mensaje_consola.emit(f"< {respuesta}")
                print(f"[panel_conexion] recibe {respuesta!r}", flush=True)
                baja = respuesta.strip().lower()
                if baja == "ok":
                    return True
                if baja.startswith("error") or "alarm" in baja:
                    return False
            print("[panel_conexion] sin respuesta ok/timeout", flush=True)
            return False
        except Exception as error:
            self.mensaje_consola.emit(f"! error serie: {error}")
            print(f"[panel_conexion] error serie {error}", flush=True)
            return False