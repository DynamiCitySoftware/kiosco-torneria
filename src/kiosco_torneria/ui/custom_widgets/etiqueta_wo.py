# Ruta: src/kiosco_torneria/ui/custom_widgets/etiqueta_wo.py
from __future__ import annotations

from PyQt6.QtWidgets import QLabel


class EtiquetaWO(QLabel):
    """Muestra WO y MO asociadas. Solo presenta, no decide."""

    def __init__(self, wo_id: int | None, mo_id: int | None, parent=None) -> None:
        super().__init__(parent)
        # wo_id es VALOR GENERICO, ej real 44 para corte-en-plato de WH/MO/00043
        # mo_id es VALOR GENERICO, ej real 43
        if wo_id is not None and mo_id is not None:
            self.setText(f"WO asociada: {wo_id} de MO {mo_id}")
        elif wo_id is not None:
            self.setText(f"WO asociada: {wo_id}")
        else:
            self.setText("sin asociar (modo libre)")