"""Redondeo y formato de montos en pesos chilenos y UF."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

__all__ = [
    "a_decimal",
    "formatear_clp",
    "formatear_monto",
    "formatear_numero",
    "formatear_uf",
    "redondear",
]

CENTESIMO = Decimal("0.01")
UNIDAD = Decimal("1")


def a_decimal(valor: object) -> Decimal:
    """Convierte números y textos a :class:`Decimal` sin pasar por ``float``.

    Acepta ``1500``, ``"1500"``, ``"1.500,50"`` (formato chileno) y ``"1500.50"``.
    """
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, bool):
        raise ValueError(f"No es un monto: {valor!r}")
    if isinstance(valor, int):
        return Decimal(valor)
    if isinstance(valor, float):
        return Decimal(repr(valor))
    texto = str(valor).strip().replace("$", "").replace(" ", "")
    if not texto:
        raise ValueError("Monto vacío")
    if "," in texto:
        # Formato chileno: punto de miles y coma decimal.
        texto = texto.replace(".", "").replace(",", ".")
    elif texto.count(".") > 1 or (texto.count(".") == 1 and len(texto.split(".")[1]) == 3):
        # "1.500" o "1.500.000": puntos de miles.
        texto = texto.replace(".", "")
    try:
        return Decimal(texto)
    except ArithmeticError as e:
        raise ValueError(f"No es un monto: {valor!r}") from e


def redondear(valor: Decimal, moneda: str = "CLP") -> Decimal:
    """Pesos al entero más cercano y UF a dos decimales, con redondeo comercial (0,5 sube)."""
    paso = UNIDAD if moneda.upper() == "CLP" else CENTESIMO
    return valor.quantize(paso, rounding=ROUND_HALF_UP)


def formatear_numero(valor: Decimal | int, decimales: int = 0) -> str:
    """Número con punto de miles y coma decimal: ``1234567.5`` → ``'1.234.567,50'``."""
    valor = Decimal(valor)
    paso = Decimal(1).scaleb(-decimales)
    redondeado = valor.quantize(paso, rounding=ROUND_HALF_UP)
    signo = "-" if redondeado < 0 else ""
    entero, _, fraccion = f"{abs(redondeado):.{decimales}f}".partition(".")
    entero = f"{int(entero):,}".replace(",", ".")
    return f"{signo}{entero},{fraccion}" if decimales else f"{signo}{entero}"


def formatear_clp(valor: Decimal | int) -> str:
    """``1234567`` → ``'$1.234.567'``; los negativos quedan como ``'-$1.234'``."""
    texto = formatear_numero(valor, 0)
    return f"-${texto[1:]}" if texto.startswith("-") else f"${texto}"


def formatear_uf(valor: Decimal | int, decimales: int = 2) -> str:
    """``Decimal('1234.5')`` → ``'UF 1.234,50'``."""
    return f"UF {formatear_numero(valor, decimales)}"


def formatear_monto(valor: Decimal | int, moneda: str = "CLP") -> str:
    """Formatea según la moneda: pesos o UF."""
    return formatear_clp(valor) if moneda.upper() == "CLP" else formatear_uf(valor)

