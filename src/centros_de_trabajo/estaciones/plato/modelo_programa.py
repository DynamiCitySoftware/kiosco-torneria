# Ruta: src/centros_de_trabajo/estaciones/plato/modelo_programa.py en PC LAB - reemplazar TODO el archivo
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


MAX_LINEAS = 20000
MAX_BYTES = 500 * 1024

# VALOR REAL para tu fierro actual: solo X e Y. El eje A no existe, se elimina.
COMANDOS_PERMITIDOS = {"G0", "G1", "G4", "G21", "G90", "G91", "F"}
EJES_PERMITIDOS = {"X", "Y"}


@dataclass(frozen=True)
class ErrorG:
    linea_nro: int
    texto: str
    motivo: str


@dataclass
class ProgramaG:
    nombre: str
    lineas: list[str] = field(default_factory=list)

    @classmethod
    def desde_texto(cls, nombre: str, texto: str) -> ProgramaG:
        return cls(nombre=nombre, lineas=texto.splitlines())

    @classmethod
    def desde_archivo(cls, ruta: Path) -> ProgramaG:
        datos = ruta.read_bytes()
        if len(datos) > MAX_BYTES:
            raise ValueError(f"{ruta.name}: supera {MAX_BYTES} bytes")
        return cls.desde_texto(ruta.name, datos.decode("utf-8"))

    def _sin_comentario(self, linea: str) -> str:
        sin_puntoycoma = linea.split(";")[0]
        out = []
        dentro = False
        for ch in sin_puntoycoma:
            if ch == "(":
                dentro = True
                continue
            if ch == ")":
                dentro = False
                continue
            if not dentro:
                out.append(ch)
        return "".join(out).strip()

    def validar_para_plato(self) -> list[ErrorG]:
        import math
        import re

        errores: list[ErrorG] = []
        if not self.lineas:
            return [ErrorG(0, "", "archivo vacío")]
        if len(self.lineas) > MAX_LINEAS:
            return [ErrorG(0, "", f"supera {MAX_LINEAS} líneas")]

        patron = re.compile(r"([A-Za-z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
        g21 = False
        g90 = False
        g91 = False
        feed: float | None = None

        for nro, cruda in enumerate(self.lineas, start=1):
            limpia = self._sin_comentario(cruda)
            if not limpia:
                continue
            palabras: list[tuple[str, float, str]] = []
            pos = 0
            invalido = None
            for m in patron.finditer(limpia):
                if limpia[pos:m.start()].strip():
                    invalido = limpia[pos:m.start()].strip()
                    break
                letra = m.group(1).upper()
                try:
                    val = float(m.group(2))
                except ValueError:
                    invalido = m.group(0)
                    break
                if not math.isfinite(val):
                    invalido = m.group(0)
                    break
                palabras.append((letra, val, m.group(0)))
                pos = m.end()
            if invalido is None and limpia[pos:].strip():
                invalido = limpia[pos:].strip()
            if invalido is not None or not palabras:
                errores.append(ErrorG(nro, cruda, f"palabra o valor inválido: {invalido or limpia}"))
                continue

            codigos_g: list[str] = []
            mal = False
            for letra, val, orig in palabras:
                if letra == "G":
                    if not val.is_integer():
                        errores.append(ErrorG(nro, cruda, f"código G inválido: {orig}"))
                        mal = True
                        continue
                    cod = f"G{int(val)}"
                    if cod not in COMANDOS_PERMITIDOS:
                        errores.append(ErrorG(nro, cruda, f"{cod} bloqueado para plato"))
                        mal = True
                        continue
                    codigos_g.append(cod)
                elif letra == "A":
                    errores.append(ErrorG(nro, cruda, "eje A no existe en este equipo, solo X/Y"))
                    mal = True
                elif letra in ("X", "Y"):
                    pass
                elif letra in ("Z",):
                    errores.append(ErrorG(nro, cruda, f"eje {letra} no permitido en plato, solo X/Y"))
                    mal = True
                elif letra not in ("F", "P"):
                    errores.append(ErrorG(nro, cruda, f"comando no permitido para plato: {orig}"))
                    mal = True

            movs = [c for c in codigos_g if c in ("G0", "G1")]
            if len(movs) > 1:
                errores.append(ErrorG(nro, cruda, "no se permiten varios modos de movimiento en la misma línea"))
                mal = True
            if any(l == "X" or l == "Y" for l, _, _ in palabras) and not movs:
                # X/Y sueltos sin G0/G1 en esa línea
                # Se permite si la línea es solo F o modal, si no es error.
                if not codigos_g:
                    errores.append(ErrorG(nro, cruda, "eje X/Y solo se permite en bloques G0 o G1"))
                    mal = True
            if any(l == "P" for l, _, _ in palabras) and "G4" not in codigos_g:
                errores.append(ErrorG(nro, cruda, "el parámetro P solo se permite con G4"))
                mal = True
            if sum(1 for l, _, _ in palabras if l == "F") > 1:
                errores.append(ErrorG(nro, cruda, "hay más de un valor F en la línea"))
                mal = True
            if mal:
                continue

            if "G21" in codigos_g:
                g21 = True
            if "G90" in codigos_g:
                g90 = True
                g91 = False
            if "G91" in codigos_g:
                g91 = True
                g90 = False
            fs = [v for l, v, _ in palabras if l == "F"]
            if fs:
                feed = fs[0]
                if feed <= 0:
                    errores.append(ErrorG(nro, cruda, "la velocidad F debe ser mayor que cero"))

            if not movs:
                continue
            if not g21:
                errores.append(ErrorG(nro, cruda, "el movimiento requiere G21 activo"))
            if not (g90 or g91):
                errores.append(ErrorG(nro, cruda, "el movimiento requiere G90 o G91 activo"))
            if movs[0] == "G1":
                if feed is None:
                    errores.append(ErrorG(nro, cruda, "G1 requiere una velocidad F definida"))
                elif feed <= 0:
                    errores.append(ErrorG(nro, cruda, "G1 requiere una velocidad F mayor que cero"))
        return errores

    def movimientos(self) -> list[str]:
        movs = []
        for cruda in self.lineas:
            limpia = self._sin_comentario(cruda).upper()
            if limpia.startswith("G0") or limpia.startswith("G1"):
                movs.append(limpia)
        return movs