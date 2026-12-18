# Ruta: src/kiosco_torneria/core/controlador_wo.py
from __future__ import annotations

from kiosco_torneria.backends.base import Backend, Resultado
from kiosco_torneria.core.ordenes import Orden
from kiosco_torneria.diario.diario import DiarioKiosco, ProgresoWO


class ControladorWO:
    """Coordina backend Odoo/fake + diario local para una WO concreta."""

    def __init__(
        self,
        backend_a_usar: Backend | None,
        diario: DiarioKiosco | None,
        wo_id: int | None,
        mo_id: int | None,
    ) -> None:
        # backend_a_usar es VALOR GENERICO, hay que pasar el objeto real.
        # Ej real: FakeBackend para prueba u OdooBackend para producción.
        # diario es VALOR GENERICO, hay que pasar el objeto real o None.
        # Ej real: DiarioKiosco(Path("/var/lib/kiosco/diario.json")).
        # wo_id es VALOR GENERICO, hay que pasar el id real de Odoo.
        # Ej real: 11 para WO1 de MO1, 13 para WO de horno.
        # mo_id es VALOR GENERICO, hay que pasar el id real de MO.
        # Ej real: 5 para MO1, 6 para MO2.
        self._backend = backend_a_usar
        self._diario = diario
        self._wo_id = wo_id
        self._mo_id = mo_id

    def al_iniciar(self, programa_nombre: str, puerto: str | None) -> Resultado | None:
        # programa_nombre es VALOR GENERICO, hay que pasar el nombre real del archivo.
        # Ej real: "plato_01_1.nc" o "templado.curva".
        # puerto es VALOR GENERICO, hay que pasar la ruta real o None si no hay conexión.
        # Ej real: "/dev/serial/by-path/pci-0000:00:10.0-usb-0:2:1.0-port0".
        res = None
        if self._backend is not None and self._wo_id is not None:
            res = self._backend.enviar(Orden.INICIAR, self._wo_id)
            print(f"[controlador] odoo iniciar wo={self._wo_id} ok={res.ok} msg={res.mensaje}", flush=True)
        if self._diario is not None and self._wo_id is not None:
            self._diario.guardar(
                ProgresoWO(
                    mo_id=self._mo_id or 0,
                    wo_id=self._wo_id,
                    programa_nombre=programa_nombre,
                    lineas_confirmadas=0,
                    puerto=puerto,
                    link_plano=None,
                )
            )
        return res

    def al_guardar_progreso(self, programa_nombre: str, lineas_confirmadas: int, puerto: str | None) -> None:
        if self._diario is None or self._wo_id is None:
            return
        self._diario.guardar(
            ProgresoWO(
                mo_id=self._mo_id or 0,
                wo_id=self._wo_id,
                programa_nombre=programa_nombre,
                lineas_confirmadas=lineas_confirmadas,
                puerto=puerto,
                link_plano=None,
            )
        )

    def al_terminar_ok(self) -> Resultado | None:
        res = None
        if self._backend is not None and self._wo_id is not None:
            res = self._backend.enviar(Orden.TERMINAR, self._wo_id)
            print(f"[controlador] odoo terminar wo={self._wo_id} ok={res.ok} msg={res.mensaje}", flush=True)
            if res.ok and self._diario is not None:
                self._diario.limpiar(self._wo_id)
        return res