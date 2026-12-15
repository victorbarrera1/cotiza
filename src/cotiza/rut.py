"""Validación y formato del RUT chileno (algoritmo módulo 11)."""

from __future__ import annotations

import re

__all__ = ["RutInvalido", "calcular_dv", "es_valido", "formatear", "limpiar", "validar"]

_PERMITIDOS = re.compile(r"^\d{1,9}[\dK]$")


class RutInvalido(ValueError):
    """El texto no es un RUT válido."""


def limpiar(rut: str) -> str:
    """Quita puntos, guion y espacios, y deja la K en mayúscula.

    ``'12.345.678-5'`` → ``'123456785'``.
    """
    return re.sub(r"[.\-\s]", "", str(rut)).upper()


def calcular_dv(cuerpo: int | str) -> str:
    """Dígito verificador del número de RUT sin DV: ``calcular_dv(12345678)`` → ``'5'``."""
    texto = re.sub(r"[.\s]", "", str(cuerpo))
    if not texto.isdigit():
        raise RutInvalido(f"El cuerpo del RUT debe ser numérico: {cuerpo!r}")
    suma = 0
    factor = 2
    for digito in reversed(texto):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def es_valido(rut: str) -> bool:
    """``True`` si el RUT tiene formato correcto y su dígito verificador cuadra."""
    limpio = limpiar(rut)
    if not _PERMITIDOS.match(limpio) or int(limpio[:-1]) == 0:
        return False
    return calcular_dv(limpio[:-1]) == limpio[-1]


def formatear(rut: str, puntos: bool = True) -> str:
    """Formato estándar: ``'12.345.678-5'`` (o ``'12345678-5'`` con ``puntos=False``).

    No valida el dígito verificador; para eso usa :func:`validar`.
    """
    limpio = limpiar(rut)
    if not _PERMITIDOS.match(limpio):
        raise RutInvalido(f"Formato de RUT no reconocido: {rut!r}")
    cuerpo, dv = limpio[:-1].lstrip("0") or "0", limpio[-1]
    if puntos:
        cuerpo = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo}-{dv}"


def validar(rut: str, puntos: bool = True) -> str:
    """Devuelve el RUT formateado o lanza :class:`RutInvalido` con el DV correcto si no cuadra."""
    limpio = limpiar(rut)
    if not _PERMITIDOS.match(limpio):
        raise RutInvalido(f"Formato de RUT no reconocido: {rut!r}")
    esperado = calcular_dv(limpio[:-1])
    if esperado != limpio[-1]:
        raise RutInvalido(
            f"El dígito verificador de {rut!r} no cuadra: debería ser {esperado} "
            f"({formatear(limpio[:-1] + esperado, puntos)})."
        )
    if int(limpio[:-1]) == 0:
        raise RutInvalido(f"El RUT no puede ser cero: {rut!r}")
    return formatear(limpio, puntos)
