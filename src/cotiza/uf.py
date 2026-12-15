"""Valor de la UF para convertir cotizaciones en UF a pesos.

Si `altiro <https://github.com/victorbarrera1/altiro>`_ está instalado se usa su
cliente (CMF con respaldo en mindicador.cl). Si no, se consulta mindicador.cl
directamente, sin dependencias extra.
"""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal

from cotiza import __version__

__all__ = ["UFNoDisponible", "valor_uf"]

URL_MINDICADOR = "https://mindicador.cl/api/uf/{fecha}"
USER_AGENT = f"cotiza/{__version__} (+https://github.com/victorbarrera1/cotiza)"

Abridor = Callable[[str], bytes]


class UFNoDisponible(RuntimeError):
    """No se pudo obtener el valor de la UF."""


def _abrir(url: str) -> bytes:
    solicitud = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(solicitud, timeout=10) as respuesta:  # noqa: S310 - URL fija https
        return respuesta.read()


def _desde_altiro(fecha: date) -> tuple[Decimal, date] | None:
    try:
        from altiro.indicadores import Indicadores
    except ImportError:
        return None
    v = Indicadores().valor("uf", fecha)
    return Decimal(str(v.valor)), v.fecha


def _desde_mindicador(fecha: date, abrir: Abridor) -> tuple[Decimal, date]:
    url = URL_MINDICADOR.format(fecha=fecha.strftime("%d-%m-%Y"))
    try:
        datos = json.loads(abrir(url))
        serie = datos["serie"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise UFNoDisponible(f"mindicador.cl no respondió bien: {e}") from e
    if not serie:
        raise UFNoDisponible(f"mindicador.cl no tiene la UF del {fecha:%d-%m-%Y}")
    punto = serie[0]
    publicada = datetime.fromisoformat(punto["fecha"].replace("Z", "+00:00")).date()
    return Decimal(str(punto["valor"])), publicada


def valor_uf(
    fecha: date | None = None,
    abrir: Abridor | None = None,
    usar_altiro: bool = True,
) -> tuple[Decimal, date]:
    """Devuelve ``(valor, fecha)`` de la UF del día pedido (hoy si no se indica)."""
    fecha = fecha or date.today()
    if usar_altiro and abrir is None:
        try:
            encontrado = _desde_altiro(fecha)
        except Exception:  # noqa: BLE001 - si altiro falla, se intenta mindicador
            encontrado = None
        if encontrado:
            return encontrado
    return _desde_mindicador(fecha, abrir or _abrir)
