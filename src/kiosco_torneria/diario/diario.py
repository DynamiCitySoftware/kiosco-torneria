# Ruta: src/centros_de_trabajo/diario/diario.py en PC LAB - archivo nuevo completo
from __future__ import annotations
import json
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass
class ProgresoWO:
    mo_id: int
    wo_id: int
    programa_nombre: str
    lineas_confirmadas: int
    puerto: str | None
    link_plano: str | None = None

class DiarioKiosco:
    """Guarda progreso local para retomar tras apagar. No reemplaza a Odoo."""
    def __init__(self, ruta: Path) -> None:
        # ruta es VALOR GENERICO, ej Path("/tmp/kiosco_diario.json") en test, Path("/var/lib/kiosco/diario.json") en real
        self._ruta = ruta
    def _leer_todo(self) -> dict:
        if not self._ruta.exists():
            return {}
        try:
            return json.loads(self._ruta.read_text(encoding="utf-8"))
        except Exception:
            return {}
    def _escribir_todo(self, datos: dict) -> None:
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

    def guardar(self, progreso):
        datos = self._leer_todo()
        print(f"[diario] debug leer={datos} ruta={self._ruta}", flush=True)
        datos[str(progreso.wo_id)] = asdict(progreso)
        print(f"[diario] debug a_escribir={datos}", flush=True)
        self._escribir_todo(datos)
        print(f"[diario] debug en_disco={self._ruta.read_text(encoding='utf-8')}", flush=True)
        
    def cargar(self, wo_id: int) -> ProgresoWO | None:
        datos = self._leer_todo()
        crudo = datos.get(str(wo_id))
        if crudo is None:
            return None
        print(f"[diario] retomado wo={wo_id} programa={crudo.get('programa_nombre')}", flush=True)
        return ProgresoWO(**crudo)
        
    def limpiar(self, wo_id: int) -> None:
        datos = self._leer_todo()
        datos.pop(str(wo_id), None)
        self._escribir_todo(datos)
        print(f"[diario] ruta={self._ruta}", flush=True)
        print(f"[diario] contenido={self._ruta.read_text(encoding='utf-8')}", flush=True)
        print(f"[diario] limpiado wo={wo_id}", flush=True)