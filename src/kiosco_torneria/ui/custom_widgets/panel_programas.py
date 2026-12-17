# Ruta: src/kiosco_torneria/ui/custom_widgets/panel_programas.py en PC LAB - archivo nuevo completo
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PyQt6.QtWidgets import QLabel, QListWidget, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget


class PanelProgramas(QWidget):
    """Lista, visor, CARGAR y EJECUTAR. Delega listado y validez a funciones inyectadas."""

    def __init__(
        self,
        carpeta: Path,
        listar_fn: Callable[[Path], list],
        titulo: str = "2) Programas",
        parent=None,
    ) -> None:
        super().__init__(parent)
        # carpeta es VALOR GENERICO, ej real Path("src/kiosco_torneria/estaciones/plato/programas")
        # listar_fn es VALOR GENERICO, ej real listar_programas de plato u horno
        self._carpeta = carpeta
        self._listar_fn = listar_fn
        self._entradas: list = []
        self.programa_cargado = None

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(titulo))
        self.etiqueta_estado = QLabel("Sin programa cargado")
        self.lista = QListWidget()
        self.visor = QPlainTextEdit()
        self.visor.setReadOnly(True)
        self.visor.setMaximumBlockCount(2000)
        self.etiqueta_detalle = QLabel("Detalle: -")
        self.etiqueta_detalle.setWordWrap(True)
        self.boton_cargar = QPushButton("CARGAR")
        self.boton_ejecutar = QPushButton("EJECUTAR")
        self.boton_ejecutar.setEnabled(False)
        self.boton_actualizar = QPushButton("ACTUALIZAR LISTA")
        lay.addWidget(self.etiqueta_estado)
        lay.addWidget(self.lista)
        lay.addWidget(self.visor)
        lay.addWidget(self.etiqueta_detalle)
        lay.addWidget(self.boton_cargar)
        lay.addWidget(self.boton_ejecutar)
        lay.addWidget(self.boton_actualizar)

        self.lista.currentRowChanged.connect(self._al_seleccionar)
        self.boton_cargar.clicked.connect(self._al_cargar)
        self.boton_actualizar.clicked.connect(self.recargar)
        self.recargar()

    def recargar(self) -> None:
        print(f"[panel_programas] listando {self._carpeta}", flush=True)
        self._entradas = self._listar_fn(self._carpeta)
        self.lista.clear()
        for entrada in self._entradas:
            marca = "OK" if entrada.valido else "ERROR"
            self.lista.addItem(f"[{marca}] {entrada.nombre} ({entrada.cantidad_lineas} lin)")
        print(f"[panel_programas] encontrados={len(self._entradas)}", flush=True)
        if self._entradas:
            self.lista.setCurrentRow(0)
        else:
            self.visor.clear()

    def entrada_seleccionada(self):
        fila = self.lista.currentRow()
        if fila < 0 or fila >= len(self._entradas):
            return None
        return self._entradas[fila]

    def _al_seleccionar(self, fila: int) -> None:
        entrada = self.entrada_seleccionada()
        if entrada is None:
            return
        if entrada.programa is None:
            self.visor.clear()
            self.etiqueta_detalle.setText(f"Detalle: {entrada.nombre} -> {entrada.error_carga}")
            return
        self.visor.setPlainText("\n".join(entrada.programa.lineas))
        if entrada.valido:
            self.etiqueta_detalle.setText(f"Detalle: {entrada.nombre} válido, {entrada.cantidad_lineas} líneas")
        else:
            resumen = "; ".join(f"L{e.linea_nro}: {e.motivo}" for e in entrada.errores[:3])
            self.etiqueta_detalle.setText(f"Detalle: {entrada.nombre} inválido -> {resumen}")

    def _al_cargar(self) -> None:
        entrada = self.entrada_seleccionada()
        if entrada is None or not entrada.valido or entrada.programa is None:
            self.programa_cargado = None
            self.boton_ejecutar.setEnabled(False)
            self.etiqueta_estado.setText("No cargado: programa inválido")
            return
        self.programa_cargado = entrada
        self.boton_ejecutar.setEnabled(True)
        self.etiqueta_estado.setText(f"Cargado: {entrada.nombre}")