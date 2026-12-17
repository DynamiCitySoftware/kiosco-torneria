# ui_plato.py
from __future__ import annotations

from pathlib import Path
import time

from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from kiosco_torneria.backends.base import Backend
from kiosco_torneria.core.ordenes import Orden
from kiosco_torneria.diario.diario import DiarioKiosco, ProgresoWO
from kiosco_torneria.estaciones.inventario_puertos import listar_puertos
from kiosco_torneria.estaciones.plato.catalogo_programas import listar_programas
from kiosco_torneria.estaciones.plato.ejecutor_plato import ejecutar_programa
from kiosco_torneria.ui.custom_widgets.etiqueta_wo import EtiquetaWO
from kiosco_torneria.ui.custom_widgets.panel_conexion import PanelConexion
from kiosco_torneria.ui.custom_widgets.panel_programas import PanelProgramas


TIMEOUT_SERIE_SEG = 2.0
LIMITE_X_MAX = 200.0
LIMITE_Y_MAX = 3.0


class VentanaPlato(QMainWindow):
    """UI del plato: programas G, jog X/Y, consola, Odoo y diario."""

    def __init__(
        self,
        carpeta_programas: Path,
        wo_id: int | None = None,
        mo_id: int | None = None,
        backend_a_usar: Backend | None = None,
        diario: DiarioKiosco | None = None,
        kiosco: bool = False,
    ) -> None:
        super().__init__()

        self._carpeta = carpeta_programas
        self._wo_id = wo_id
        self._mo_id = mo_id
        self._backend = backend_a_usar
        self._diario = diario
        self._pos_x = 0.0
        self._pos_y = 0.0

        titulo = "Plato - Programas G"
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

        self._panel_programas = PanelProgramas(
            carpeta=carpeta_programas,
            listar_fn=listar_programas,
            validar_fn=lambda programa: programa.validar_para_plato(),
            detalle_vacio="Detalle: carpeta sin programas .nc/.tap",
        )
        self._panel_programas.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        medio.addWidget(self._panel_programas, stretch=1)

        panel_jog = QWidget()
        panel_jog.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        lay_jog = QVBoxLayout()
        lay_jog.addWidget(QLabel("4) Control manual"))

        lay_jog.addWidget(QLabel("X Step size:"))
        self._step_x = QDoubleSpinBox()
        self._step_x.setRange(0.1, 10.0)
        self._step_x.setValue(1.0)
        lay_jog.addWidget(self._step_x)

        lay_jog.addWidget(QLabel("Y Step size:"))
        self._step_y = QDoubleSpinBox()
        self._step_y.setRange(0.1, 10.0)
        self._step_y.setValue(1.0)
        lay_jog.addWidget(self._step_y)

        lay_jog.addWidget(QLabel("Feed rate:"))
        self._feed = QDoubleSpinBox()
        self._feed.setRange(1.0, 1000.0)
        self._feed.setValue(102.0)
        lay_jog.addWidget(self._feed)

        self._btn_x_menos = QPushButton("X-")
        self._btn_x_mas = QPushButton("X+")
        self._btn_y_menos = QPushButton("Y-")
        self._btn_y_mas = QPushButton("Y+")

        lay_jog.addWidget(self._btn_x_menos)
        lay_jog.addWidget(self._btn_x_mas)
        lay_jog.addWidget(self._btn_y_menos)
        lay_jog.addWidget(self._btn_y_mas)

        self._etiqueta_pos = QLabel(
            f"Pos X: 0.0 / {LIMITE_X_MAX:g} | "
            f"Pos Y: 0.0 / {LIMITE_Y_MAX:g}"
        )
        self._etiqueta_pos.setWordWrap(True)
        lay_jog.addWidget(self._etiqueta_pos)
        lay_jog.addStretch(1)
        panel_jog.setLayout(lay_jog)
        medio.addWidget(panel_jog, stretch=1)

        layout.addLayout(medio, stretch=1)

        linea2 = QFrame()
        linea2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(linea2)

        layout.addWidget(QLabel("3) Consola"))

        fila_consola = QHBoxLayout()
        panel_consola = QWidget()
        panel_consola.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        lay_cons = QVBoxLayout()

        self._consola_vista = QPlainTextEdit()
        self._consola_vista.setReadOnly(True)
        self._consola_vista.setPlaceholderText(
            "Consola GRBL: conectá y enviá $$"
        )
        self._consola_vista.setMinimumHeight(140)

        self._consola_entrada = QLineEdit()
        self._consola_entrada.setText("$$")
        self._boton_enviar = QPushButton("ENVIAR")

        fila_envio = QHBoxLayout()
        fila_envio.addWidget(self._consola_entrada, stretch=1)
        fila_envio.addWidget(self._boton_enviar)

        lay_cons.addWidget(self._consola_vista)
        lay_cons.addLayout(fila_envio)
        panel_consola.setLayout(lay_cons)

        relleno = QWidget()
        relleno.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        fila_consola.addWidget(panel_consola, stretch=1)
        fila_consola.addWidget(relleno, stretch=1)
        layout.addLayout(fila_consola)

        contenedor.setLayout(layout)
        self.setCentralWidget(contenedor)

        self._panel_programas.ejecucion_solicitada.connect(self._al_ejecutar)
        self._conexion.mensaje_consola.connect(
            self._consola_vista.appendPlainText
        )
        self._boton_enviar.clicked.connect(self._al_enviar_consola)
        self._consola_entrada.returnPressed.connect(self._al_enviar_consola)

        self._btn_x_mas.clicked.connect(
            lambda: self.mover_jog("X", self._step_x.value(), self._feed.value())
        )
        self._btn_x_menos.clicked.connect(
            lambda: self.mover_jog("X", -self._step_x.value(), self._feed.value())
        )
        self._btn_y_mas.clicked.connect(
            lambda: self.mover_jog("Y", self._step_y.value(), self._feed.value())
        )
        self._btn_y_menos.clicked.connect(
            lambda: self.mover_jog("Y", -self._step_y.value(), self._feed.value())
        )

        if kiosco:
            self.showFullScreen()

        self._restaurar_diario()

    @property
    def _serie(self):
        """Conserva el acceso interno al puerto que usaban los métodos de la ventana."""
        return self._conexion.serie

    @property
    def puerto_conectado(self) -> str | None:
        return self._conexion.puerto_conectado

    @property
    def programa_cargado(self):
        return self._panel_programas.programa_cargado

    def recargar(self) -> None:
        self._panel_programas.recargar()

    def recargar_puertos(self) -> None:
        self._conexion.recargar_puertos()

    def _entrada_seleccionada(self):
        return self._panel_programas.entrada_seleccionada()

    def _al_cargar(self) -> None:
        self._panel_programas.cargar()
        entrada = self.programa_cargado
        if entrada is not None:
            sufijo = f" (WO {self._wo_id})" if self._wo_id is not None else ""
            self._panel_programas.establecer_estado(
                f"Cargado: {entrada.nombre}{sufijo}"
            )
            print(
                f"[ui_plato] cargado {entrada.nombre} "
                f"lineas={entrada.cantidad_lineas} wo={self._wo_id}; "
                "ejecutar habilitado",
                flush=True,
            )

    def _al_ejecutar(self) -> None:
        entrada = self.programa_cargado

        if entrada is None or entrada.programa is None:
            self._panel_programas.bloquear_ejecucion(
                "No hay un programa cargado y válido"
            )
            print(
                "[ui_plato] ejecucion bloqueada: sin programa cargado",
                flush=True,
            )
            return

        errores = entrada.programa.validar_para_plato()
        if not entrada.valido or errores:
            self._panel_programas.bloquear_ejecucion(
                "Ejecución bloqueada: el programa no es válido",
                descartar_programa=True,
            )
            print(
                f"[ui_plato] ejecucion bloqueada {entrada.nombre} "
                f"errores={[(error.linea_nro, error.motivo) for error in errores]}",
                flush=True,
            )
            return

        if self._serie is None:
            self._panel_programas.bloquear_ejecucion(
                "Ejecución bloqueada: controlador desconectado"
            )
            print(
                "[ui_plato] ejecucion bloqueada: sin conexion serie",
                flush=True,
            )
            return

        if self._backend is not None and self._wo_id is not None:
            res = self._backend.enviar(Orden.INICIAR, self._wo_id)
            print(
                f"[ui_plato] odoo iniciar wo={self._wo_id} "
                f"ok={res.ok} msg={res.mensaje}",
                flush=True,
            )

        if self._diario is not None and self._wo_id is not None:
            self._diario.guardar(
                ProgresoWO(
                    mo_id=self._mo_id or 0,
                    wo_id=self._wo_id,
                    programa_nombre=entrada.nombre,
                    lineas_confirmadas=0,
                    puerto=self.puerto_conectado,
                    link_plano=None,
                )
            )

        self._panel_programas.boton_ejecutar.setEnabled(False)
        print(
            f"[ui_plato] comienza ejecucion estacion=plato "
            f"wo={self._wo_id} programa={entrada.nombre} "
            f"puerto={self.puerto_conectado}",
            flush=True,
        )

        resultado = ejecutar_programa(entrada.programa, self._enviar_y_leer)

        if self._diario is not None and self._wo_id is not None:
            self._diario.guardar(
                ProgresoWO(
                    mo_id=self._mo_id or 0,
                    wo_id=self._wo_id,
                    programa_nombre=entrada.nombre,
                    lineas_confirmadas=resultado.lineas_enviadas,
                    puerto=self.puerto_conectado,
                    link_plano=None,
                )
            )

        if resultado.ok:
            self._panel_programas.establecer_estado(
                f"{entrada.nombre}: {resultado.mensaje}"
            )
            print(
                f"[ui_plato] ejecucion finalizada nombre={entrada.nombre} "
                f"wo={self._wo_id} lineas={resultado.lineas_enviadas} "
                "estacion=plato",
                flush=True,
            )

            if self._backend is not None and self._wo_id is not None:
                res = self._backend.enviar(Orden.TERMINAR, self._wo_id)
                print(
                    f"[ui_plato] odoo terminar wo={self._wo_id} "
                    f"ok={res.ok} msg={res.mensaje}",
                    flush=True,
                )
                if self._diario is not None:
                    self._diario.limpiar(self._wo_id)
        else:
            self._panel_programas.establecer_estado(
                f"{entrada.nombre}: {resultado.mensaje}"
            )
            print(
                f"[ui_plato] ejecucion detenida nombre={entrada.nombre} "
                f"wo={self._wo_id} linea={resultado.linea_fallida} "
                f"confirmadas={resultado.lineas_enviadas}",
                flush=True,
            )

        self._panel_programas.boton_ejecutar.setEnabled(False)

    def _restaurar_diario(self) -> None:
        if self._diario is None or self._wo_id is None:
            return

        previo = self._diario.cargar(self._wo_id)
        if previo is not None:
            self._panel_programas.establecer_estado(
                f"Retomado: {previo.programa_nombre} "
                f"con {previo.lineas_confirmadas} confirmadas"
            )

    def _desconectar(self, motivo: str) -> None:
        self._conexion.desconectar(motivo)

    def _al_conectar(self) -> None:
        self._conexion.toggle()

    def _al_enviar_consola(self) -> None:
        texto = self._consola_entrada.text().strip()
        if not texto or self._serie is None:
            self._consola_vista.appendPlainText(
                "! no hay conexión, presioná CONECTAR primero"
            )
            return

        upper = texto.upper()
        if upper.startswith("G") or upper.startswith("M") or upper.startswith("$J"):
            self._consola_vista.appendPlainText(
                f"! bloqueado en consola MVP: {texto}"
            )
            print(
                f"[ui_plato] consola bloquea movimiento {texto!r}",
                flush=True,
            )
            return

        self._enviar_y_leer(texto)

    def mover_jog(self, eje: str, distancia: float, feed: float) -> bool:
        eje = eje.upper()

        if eje not in ("X", "Y"):
            print(f"[ui_plato] mover_jog eje inválido {eje!r}", flush=True)
            return False

        if self._serie is None:
            self._conexion.etiqueta_estado.setText(
                "Controller state: SIN CONEXION PARA MOVER"
            )
            print("[ui_plato] mover_jog sin conexion", flush=True)
            return False

        nueva_x = self._pos_x + (distancia if eje == "X" else 0.0)
        nueva_y = self._pos_y + (distancia if eje == "Y" else 0.0)

        if not 0.0 <= nueva_x <= LIMITE_X_MAX:
            print(
                f"[ui_plato] mover_jog bloqueado X {nueva_x} "
                f"fuera de 0..{LIMITE_X_MAX}",
                flush=True,
            )
            self._consola_vista.appendPlainText(
                f"! límite X: {nueva_x:.2f} fuera de 0..{LIMITE_X_MAX}"
            )
            return False

        if not 0.0 <= nueva_y <= LIMITE_Y_MAX:
            print(
                f"[ui_plato] mover_jog bloqueado Y {nueva_y} "
                f"fuera de 0..{LIMITE_Y_MAX}",
                flush=True,
            )
            self._consola_vista.appendPlainText(
                f"! límite Y: {nueva_y:.2f} fuera de 0..{LIMITE_Y_MAX}"
            )
            return False

        comando = f"$J=G21G91{eje}{distancia}F{feed:g}"
        print(f"[ui_plato] mover_jog envia {comando!r}", flush=True)
        self._consola_vista.appendPlainText(f"> {comando}")

        ok = self._enviar_y_leer(comando)
        if ok:
            if eje == "X":
                self._pos_x = nueva_x
            else:
                self._pos_y = nueva_y

            self._etiqueta_pos.setText(
                f"Pos X: {self._pos_x:.1f} / {LIMITE_X_MAX:g} | "
                f"Pos Y: {self._pos_y:.1f} / {LIMITE_Y_MAX:g}"
            )

        return ok

    def _enviar_y_leer(self, texto: str) -> bool:
        serie = self._serie
        if serie is None:
            self._consola_vista.appendPlainText("! no hay conexión serie")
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
                    self._consola_vista.appendPlainText(f"< {respuesta}")
                    print(f"[ui_plato] estado {respuesta!r}", flush=True)
                    continue

                self._consola_vista.appendPlainText(f"< {respuesta}")
                print(f"[ui_plato] recibe {respuesta!r}", flush=True)

                respuesta_minuscula = respuesta.strip().lower()
                if respuesta_minuscula == "ok":
                    return True
                if respuesta_minuscula.startswith("error") or "alarm" in respuesta_minuscula:
                    return False

            print("[ui_plato] sin respuesta ok/timeout", flush=True)
            return False

        except Exception as error:
            self._consola_vista.appendPlainText(f"! error serie: {error}")
            print(f"[ui_plato] error serie {error}", flush=True)
            return False

    def closeEvent(self, event) -> None:
        self._conexion.desconectar("cierre de ventana")
        super().closeEvent(event)