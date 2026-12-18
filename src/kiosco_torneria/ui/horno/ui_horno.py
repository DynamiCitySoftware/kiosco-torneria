# Ruta: src/kiosco_torneria/ui/horno/ui_horno.py en PC LAB
from __future__ import annotations
from pathlib import Path
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMainWindow, QPlainTextEdit, QPushButton, QSizePolicy, QVBoxLayout, QWidget
from kiosco_torneria.backends.base import Backend
from kiosco_torneria.core.controlador_wo import ControladorWO
from kiosco_torneria.diario.diario import DiarioKiosco
from kiosco_torneria.estaciones.inventario_puertos import listar_puertos
from kiosco_torneria.estaciones.horno.catalogo_programas import listar_programas
from kiosco_torneria.ui.custom_widgets.etiqueta_wo import EtiquetaWO
from kiosco_torneria.ui.custom_widgets.panel_conexion import PanelConexion
from kiosco_torneria.ui.custom_widgets.panel_programas import PanelProgramas

class VentanaHorno(QMainWindow):
    def __init__(self, carpeta_programas: Path, wo_id: int | None = None, mo_id: int | None = None, backend_a_usar: Backend | None = None, diario: DiarioKiosco | None = None, kiosco: bool = False) -> None:
        super().__init__()
        # carpeta_programas es VALOR GENERICO, hay que pasar la ruta real. Ej real: Path("src/kiosco_torneria/estaciones/horno/programas").
        # wo_id es VALOR GENERICO, hay que pasar el id real. Ej real: 38.
        self._carpeta = carpeta_programas
        self._wo_id = wo_id
        self._mo_id = mo_id
        self._backend = backend_a_usar
        self._diario = diario
        self._controlador = ControladorWO(backend_a_usar, diario, wo_id, mo_id)
        titulo = "Horno - Curvas"
        if wo_id is not None:
            titulo += f" | WO {wo_id}"
            if mo_id is not None:
                titulo += f" de MO {mo_id}"
        self.setWindowTitle(titulo)
        contenedor = QWidget()
        layout = QVBoxLayout()
        self._etiqueta_wo = EtiquetaWO(wo_id, mo_id)
        layout.addWidget(self._etiqueta_wo)
        self._conexion = PanelConexion(listar_puertos)
        layout.addWidget(self._conexion)
        linea1 = QFrame()
        linea1.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(linea1)
        medio = QHBoxLayout()
        self._panel_programas = PanelProgramas(carpeta=carpeta_programas, listar_fn=listar_programas, validar_fn=lambda programa: programa.validar_para_horno(), detalle_vacio="Detalle: carpeta sin programas .curva")
        self._panel_programas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        medio.addWidget(self._panel_programas, stretch=1)
        panel_horno = QWidget()
        panel_horno.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        lay_horno = QVBoxLayout()
        lay_horno.addWidget(QLabel("4) Control horno (mock)"))
        self._etiqueta_mock = QLabel("Mock: sin ejecutar")
        self._etiqueta_mock.setWordWrap(True)
        self._boton_iniciar = QPushButton("INICIAR")
        self._boton_terminar = QPushButton("TERMINAR")
        lay_horno.addWidget(self._etiqueta_mock)
        lay_horno.addWidget(self._boton_iniciar)
        lay_horno.addWidget(self._boton_terminar)
        lay_horno.addStretch(1)
        panel_horno.setLayout(lay_horno)
        medio.addWidget(panel_horno, stretch=1)
        layout.addLayout(medio, stretch=1)
        linea2 = QFrame()
        linea2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(linea2)
        layout.addWidget(QLabel("3) Consola"))
        self._consola = QPlainTextEdit()
        self._consola.setReadOnly(True)
        self._consola.setMinimumHeight(100)
        layout.addWidget(self._consola)
        contenedor.setLayout(layout)
        self.setCentralWidget(contenedor)
        self._panel_programas.ejecucion_solicitada.connect(self._al_ejecutar_mock)
        self._conexion.mensaje_consola.connect(self._consola.appendPlainText)
        self._boton_iniciar.clicked.connect(self._al_iniciar)
        self._boton_terminar.clicked.connect(self._al_terminar)
        if kiosco:
            self.showFullScreen()
        self._restaurar_diario()

    def _programa_actual_nombre(self) -> str:
        entrada = self._panel_programas.programa_cargado
        if entrada is not None:
            return entrada.nombre
        seleccionada = self._panel_programas.entrada_seleccionada()
        if seleccionada is not None:
            return seleccionada.nombre
        # "sin programa" es VALOR GENERICO, se usa solo cuando no hay selección para no frenar la prueba de Odoo.
        return "sin programa"

    def _al_iniciar(self) -> None:
        res = self._controlador.al_iniciar(self._programa_actual_nombre(), self._conexion.puerto_conectado)
        if res is None:
            self._etiqueta_mock.setText("INICIAR bloqueado: sin backend/WO")
            return
        print(f"[ui_horno] odoo iniciar wo={self._wo_id} ok={res.ok} msg={res.mensaje}", flush=True)
        self._etiqueta_mock.setText(f"INICIAR: {res.mensaje}")
        self._consola.appendPlainText(f"> INICIAR WO {self._wo_id}: {res.mensaje}")

    def _al_terminar(self) -> None:
        res = self._controlador.al_terminar_ok()
        if res is None:
            self._etiqueta_mock.setText("TERMINAR bloqueado: sin backend/WO")
            return
        print(f"[ui_horno] odoo terminar wo={self._wo_id} ok={res.ok} msg={res.mensaje}", flush=True)
        self._etiqueta_mock.setText(f"TERMINAR: {res.mensaje}")
        self._consola.appendPlainText(f"> TERMINAR WO {self._wo_id}: {res.mensaje}")

    def _al_ejecutar_mock(self) -> None:
        entrada = self._panel_programas.programa_cargado
        if entrada is None or entrada.programa is None:
            self._panel_programas.bloquear_ejecucion("No hay un programa cargado y válido")
            return
        errores = entrada.programa.validar_para_horno()
        if not entrada.valido or errores:
            self._panel_programas.bloquear_ejecucion("Ejecución bloqueada: la curva no es válida", descartar_programa=True)
            return
        self._controlador.al_guardar_progreso(entrada.nombre, len(entrada.programa.lineas), self._conexion.puerto_conectado)
        self._panel_programas.establecer_estado(f"{entrada.nombre}: mock ok")
        self._etiqueta_mock.setText(f"Mock ejecutó {entrada.nombre}")
        self._consola.appendPlainText(f"> mock ejecuta {entrada.nombre}")
        print(f"[ui_horno] mock ejecuta {entrada.nombre} wo={self._wo_id}", flush=True)
        self._panel_programas.boton_ejecutar.setEnabled(False)

    def _restaurar_diario(self) -> None:
        if self._diario is None or self._wo_id is None:
            return
        previo = self._diario.cargar(self._wo_id)
        if previo is not None:
            self._panel_programas.establecer_estado(f"Retomado: {previo.programa_nombre} con {previo.lineas_confirmadas} confirmadas")

    def closeEvent(self, event) -> None:
        self._conexion.desconectar("cierre de ventana")
        super().closeEvent(event)