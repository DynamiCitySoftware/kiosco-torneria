# Ruta: src/kiosco_torneria/estaciones/horno/modelo_programa.py en PC LAB - reemplazar TODO el archivo
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


MAX_BYTES = 100 * 1024


@dataclass(frozen=True)
class ErrorCurva:
    linea_nro: int
    texto: str
    motivo: str


@dataclass
class ProgramaCurvaTemperatura:
    nombre: str
    lineas: list[str] = field(default_factory=list)

    @classmethod
    def desde_texto(cls, nombre: str, texto: str) -> ProgramaCurvaTemperatura:
        return cls(nombre=nombre, lineas=texto.splitlines())

    @classmethod
    def desde_archivo(cls, ruta: Path) -> ProgramaCurvaTemperatura:
        datos = ruta.read_bytes()
        if len(datos) > MAX_BYTES:
            raise ValueError(f"{ruta.name}: supera {MAX_BYTES} bytes")
        return cls.desde_texto(ruta.name, datos.decode("utf-8"))

    def validar_para_horno(self) -> list[ErrorCurva]:
        if not self.lineas or not any(l.strip() for l in self.lineas):
            return [ErrorCurva(0, "", "archivo .curva vacío")]
        return []