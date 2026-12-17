# Ruta: src/kiosco_torneria/ui/custom_widgets/panel_conexion.py
from __future__ import annotations

import time
from typing import Callable

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QComboBox, QPushButton, QWidget, QVBoxLayout


BAUDIOS_POR_DEFECTO = 115200
TIMEOUT_SERIE_SEG = 2.0


class PanelConexion(QWidget):
    """Lista puertos, conecta/desconecta, reporta welcome. No sabe de G ni de curvas."""

    def __init__(self, listar_puertos_fn: Callable, parent=None) -> None:
        super().__init__(parent)
        # listar_puertos_fn es VALOR GENERICO de función, ej real: listar_puertos de estaciones.inventario_puertos
        self._listar_puertos_fn = listar_puertos_fn
        self._serie = None
        self.puerto_conectado: str | None = None

        lay = QVBoxLayout(self)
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
        lay.addLayout(fila)
        lay.addWidget(self.etiqueta_estado)

        self.boton_conectar.clicked.connect(self.toggle)
        self.boton_actualizar.clicked.connect(self.recargar_puertos)
        self.recargar_puertos()

    def recargar_puertos(self) -> None:
        puertos = self._listar_puertos_fn()
        self.combo_puerto.clear()
        for p in puertos:
            etiqueta = p.etiqueta_by_id or "(sin by-id, clon sin serie)"
            self.combo_puerto.addItem(f"{p.nombre_by_path} | {etiqueta}", userData=str(p.ruta_by_path))
        print(f"[panel_conexion] puertos={len(puertos)}", flush=True)
        if not puertos:
            self.etiqueta_estado.setText("Controller state: SIN PUERTOS")

    def toggle(self) -> None:
        if self._serie is not None:
            self.desconectar("toggle desde UI")
            return
        ruta = self.combo_puerto.currentData()
        try:
            baud = int(self.combo_baud.currentText())
        except ValueError:
            self.etiqueta_estado.setText("Controller state: BAUD INVALIDO")
            return
        if not ruta:
            self.etiqueta_estado.setText("Controller state: SIN PUERTO SELECCIONADO")
            return
        try:
            import serial
        except ImportError:
            self.etiqueta_estado.setText("Controller state: FALTA PYSERIAL")
            return
        try:
            s = serial.Serial(str(ruta), baud, timeout=TIMEOUT_SERIE_SEG)
            limite = time.monotonic() + TIMEOUT_SERIE_SEG + 2.0
            welcome = None
            while time.monotonic() < limite:
                raw = s.readline()
                if not raw:
                    continue
                txt = raw.decode(errors="replace").strip()
                if txt:
                    welcome = txt
                    break
            if welcome:
                self._serie = s
                self.puerto_conectado = str(ruta)
                self.boton_conectar.setText("DESCONECTAR")
                self.etiqueta_estado.setText(f"Controller state: IDLE | {welcome}")
                print(f"[panel_conexion] conectado {ruta} baud={baud} welcome={welcome!r}", flush=True)
            else:
                s.close()
                self.puerto_conectado = None
                self.etiqueta_estado.setText("Controller state: NO_DISPONIBLE")
        except Exception as e:
            self.puerto_conectado = None
            self.boton_conectar.setText("CONECTAR")
            self.etiqueta_estado.setText("Controller state: ERROR APERTURA")
            print(f"[panel_conexion] error abriendo {ruta}: {e}", flush=True)

    def desconectar(self, motivo: str) -> None:
        try:
            if self._serie is not None:
                self._serie.close()
        except Exception:
            pass
        self._serie = None
        self.puerto_conectado = None
        self.boton_conectar.setText("CONECTAR")
        self.etiqueta_estado.setText("Controller state: DESCONECTADO")
        print(f"[panel_conexion] desconectado motivo={motivo}", flush=True)