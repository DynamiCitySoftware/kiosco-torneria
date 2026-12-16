# Ruta: src/kiosco_torneria/estaciones/horno/catalogo_programas.py en PC LAB - archivo nuevo completo
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from kiosco_torneria.estaciones.horno.modelo_programa import ErrorCurva, ProgramaCurvaTemperatura


EXTENSIONES_PROGRAMA = {".curva"}


@dataclass(frozen=True)
class EntradaCatalogo:
    nombre: str
    ruta: Path
    programa: ProgramaCurvaTemperatura | None
    errores: list[ErrorCurva] = field(default_factory=list)
    error_carga: str | None = None

    @property
    def valido(self) -> bool:
        return self.error_carga is None and not self.errores

    @property
    def cantidad_lineas(self) -> int:
        if self.programa is None:
            return 0
        return len(self.programa.lineas)


def listar_programas(carpeta: Path) -> list[EntradaCatalogo]:
    if not carpeta.exists():
        return []
    if not carpeta.is_dir():
        raise ValueError(f"{carpeta} no es un directorio")
    archivos = sorted(
        (p for p in carpeta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES_PROGRAMA),
        key=lambda p: p.name.lower(),
    )
    entradas: list[EntradaCatalogo] = []
    for ruta in archivos:
        try:
            programa = ProgramaCurvaTemperatura.desde_archivo(ruta)
        except (OSError, ValueError, UnicodeDecodeError) as e:
            entradas.append(EntradaCatalogo(ruta.name, ruta, None, [], str(e)))
            continue
        errores = programa.validar_para_horno()
        entradas.append(EntradaCatalogo(ruta.name, ruta, programa, errores, None))
    return entradas