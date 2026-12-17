# Ruta: src/kiosco_torneria/ui/pantalla_mo.py
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QListWidget, QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget

from kiosco_torneria.backends.base import Backend
from kiosco_torneria.core.manufactura import OrdenDeManufactura, es_automatizada
from kiosco_torneria.core.ordenes import Orden, OrdenDeTrabajo
from kiosco_torneria.diario.diario import DiarioKiosco
from kiosco_torneria.estaciones.registro import TIPO_PROGRAMA_CURVA, TIPO_PROGRAMA_G, TIPO_PROGRAMA_NINGUNO


def clasificar_wos(wos: list[OrdenDeTrabajo]) -> list[tuple[OrdenDeTrabajo, str]]:
    return [(wo, "AUTO" if es_automatizada(wo) else "MANUAL") for wo in wos]


class VentanaMO(QMainWindow):
    """Lista MOs y luego WO1/WO2 de la MO elegida. Abre WS según tipo."""

    def __init__(self, backend_a_usar: Backend, carpeta_programas: Path | None = None, diario: DiarioKiosco | None = None) -> None:
        super().__init__()
        self._backend = backend_a_usar
        self._carpeta = carpeta_programas
        self._diario = diario
        self._mos: list[OrdenDeManufactura] = []
        self._wos: list[OrdenDeTrabajo] = []
        self.mo_elegida: OrdenDeManufactura | None = None
        self.wo_elegida: OrdenDeTrabajo | None = None
        self._ventana_hija = None
        self.setWindowTitle("Kiosco - Elegir MO")

        contenedor = QWidget()
        layout = QVBoxLayout()
        self._etiqueta_mo = QLabel("MOs disponibles")
        self._lista_mo = QListWidget()
        self._boton_ver_wos = QPushButton("VER WOs [F1]")
        self._etiqueta_wo = QLabel("WOs de la MO: -")
        self._lista_wo = QListWidget()
        self._etiqueta_detalle = QLabel("Detalle: -")
        self._etiqueta_detalle.setWordWrap(True)
        self._boton_abrir = QPushButton("ABRIR ESTACION SELECCIONADA [F2]")
        self._boton_terminar_manual = QPushButton("MARCAR MANUAL TERMINADA [F3]")
        layout.addWidget(self._etiqueta_mo)
        layout.addWidget(self._lista_mo)
        layout.addWidget(self._boton_ver_wos)
        layout.addWidget(self._etiqueta_wo)
        layout.addWidget(self._lista_wo)
        layout.addWidget(self._etiqueta_detalle)
        layout.addWidget(self._boton_abrir)
        layout.addWidget(self._boton_terminar_manual)
        contenedor.setLayout(layout)
        self.setCentralWidget(contenedor)

        self._boton_ver_wos.clicked.connect(self._al_ver_wos)
        self._lista_wo.currentRowChanged.connect(self._al_seleccionar_wo)
        self._boton_abrir.clicked.connect(self._al_abrir)
        self._boton_terminar_manual.clicked.connect(self._al_terminar_manual)
        self.recargar_mos()

    def recargar_mos(self) -> None:
        print("[pantalla_mo] recargar_mos inicio", flush=True)
        self._mos = self._backend.listar_mos()
        self._lista_mo.clear()
        for mo in self._mos:
            self._lista_mo.addItem(f"{mo.nombre} ({mo.estado_odoo}) [{len(mo.wos)} WO]")
        print(f"[pantalla_mo] mos={len(self._mos)}", flush=True)
        if self._mos:
            self._lista_mo.setCurrentRow(0)

    def _al_ver_wos(self) -> None:
        fila = self._lista_mo.currentRow()
        if fila < 0 or fila >= len(self._mos):
            self._etiqueta_wo.setText("Elegí una MO primero")
            return
        mo = self._mos[fila]
        self.mo_elegida = mo
        print(f"[pantalla_mo] mo_elegida={mo.nombre} id={mo.id_odoo}", flush=True)
        self._wos = self._backend.listar_wos_de_mo(mo.id_odoo)
        self._lista_wo.clear()
        for wo, marca in clasificar_wos(self._wos):
            self._lista_wo.addItem(f"[{marca}] WO {wo.id_odoo} {wo.operacion_nombre} {wo.estado_odoo} @ {wo.workcenter_nombre} [{wo.tipo_programa_requerido}]")
        self._etiqueta_wo.setText(f"WOs de {mo.nombre}: {len(self._wos)}")
        print(f"[pantalla_mo] wos={len(self._wos)} auto={[w.id_odoo for w in self._wos if es_automatizada(w)]} manual={[w.id_odoo for w in self._wos if not es_automatizada(w)]}", flush=True)
        if self._wos:
            self._lista_wo.setCurrentRow(0)

    def _al_seleccionar_wo(self, fila: int) -> None:
        if fila < 0 or fila >= len(self._wos):
            return
        wo = self._wos[fila]
        self.wo_elegida = wo
        tipo = "automatizada: abre UI de WS" if es_automatizada(wo) else "manual: solo listar + marcar terminada"
        self._etiqueta_detalle.setText(f"WO {wo.id_odoo} {wo.operacion_nombre} es {tipo} programa={wo.tipo_programa_requerido}")

    def _al_abrir(self) -> None:
        wo = self.wo_elegida
        if wo is None:
            self._etiqueta_detalle.setText("Elegí una WO primero")
            return
        if wo.tipo_programa_requerido == TIPO_PROGRAMA_NINGUNO:
            self._etiqueta_detalle.setText(f"WO {wo.id_odoo} es manual, usá MARCAR MANUAL TERMINADA")
            print(f"[pantalla_mo] abrir bloqueado WO manual {wo.id_odoo}", flush=True)
            return
        if wo.tipo_programa_requerido == TIPO_PROGRAMA_CURVA:
            self._etiqueta_detalle.setText(f"WO {wo.id_odoo} en {wo.workcenter_nombre} requiere ui_horno todavía no disponible")
            print(f"[pantalla_mo] abrir sin UI para {wo.workcenter_nombre}", flush=True)
            return
        if wo.tipo_programa_requerido != TIPO_PROGRAMA_G:
            self._etiqueta_detalle.setText(f"WO {wo.id_odoo} tipo desconocido {wo.tipo_programa_requerido}")
            return
        from kiosco_torneria.ui.plato.ui_plato import VentanaPlato
        carpeta = self._carpeta if self._carpeta is not None else Path("src/kiosco_torneria/estaciones/plato/programas")
        mo_id = self.mo_elegida.id_odoo if self.mo_elegida is not None else None
        print(f"[pantalla_mo] abriendo plato para WO {wo.id_odoo} mo={mo_id} carpeta={carpeta}", flush=True)
        self._ventana_hija = VentanaPlato(
            carpeta,
            wo_id=wo.id_odoo,
            mo_id=mo_id,
            backend_a_usar=self._backend,
            diario=self._diario,
        )
        self._ventana_hija.showNormal()

    def _al_terminar_manual(self) -> None:
        wo = self.wo_elegida
        if wo is None:
            self._etiqueta_detalle.setText("Elegí una WO primero")
            return
        if es_automatizada(wo):
            self._etiqueta_detalle.setText(f"WO {wo.id_odoo} es automatizada, usá ABRIR ESTACION")
            print(f"[pantalla_mo] terminar manual bloqueado WO auto {wo.id_odoo}", flush=True)
            return
        print(f"[pantalla_mo] terminando manual WO {wo.id_odoo}", flush=True)
        res_ini = self._backend.enviar(Orden.INICIAR, wo.id_odoo)
        print(f"[pantalla_mo] iniciar manual ret ok={res_ini.ok} msg={res_ini.mensaje}", flush=True)
        res_fin = self._backend.enviar(Orden.TERMINAR, wo.id_odoo)
        print(f"[pantalla_mo] terminar manual ret ok={res_fin.ok} msg={res_fin.mensaje}", flush=True)
        self._etiqueta_detalle.setText(f"WO {wo.id_odoo} manual: {res_fin.mensaje}")
        self._al_ver_wos()