"""Montos en palabras, como se escriben en cotizaciones y cheques chilenos."""

from __future__ import annotations

__all__ = ["numero_en_palabras", "pesos_en_palabras"]

_UNIDADES = [
    "cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
    "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
    "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
    "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve",
]  # fmt: skip
_DECENAS = ["", "", "", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta",
            "noventa"]  # fmt: skip
_CENTENAS = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos",
             "seiscientos", "setecientos", "ochocientos", "novecientos"]  # fmt: skip

_MAXIMO = 10**12 - 1


def _apocopar(texto: str) -> str:
    """'uno' → 'un' y 'veintiuno' → 'veintiún' cuando sigue un sustantivo (mil, millones, pesos)."""
    if texto.endswith("veintiuno"):
        return texto[:-9] + "veintiún"
    if texto.endswith("uno"):
        return texto[:-3] + "un"
    return texto


def _menor_que_mil(n: int) -> str:
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        decena, unidad = divmod(n, 10)
        return _DECENAS[decena] + (f" y {_UNIDADES[unidad]}" if unidad else "")
    if n == 100:
        return "cien"
    centena, resto = divmod(n, 100)
    return _CENTENAS[centena] + (f" {_menor_que_mil(resto)}" if resto else "")


def _menor_que_un_millon(n: int, apocope: bool) -> str:
    miles, resto = divmod(n, 1000)
    partes = []
    if miles == 1:
        partes.append("mil")
    elif miles:
        partes.append(f"{_apocopar(_menor_que_mil(miles))} mil")
    if resto:
        texto = _menor_que_mil(resto)
        partes.append(_apocopar(texto) if apocope else texto)
    return " ".join(partes)


def numero_en_palabras(n: int, apocope: bool = False) -> str:
    """Entero no negativo en palabras: ``1_250_000`` → ``'un millón doscientos cincuenta mil'``.

    Con ``apocope=True`` el número queda listo para ir antes de un sustantivo
    (``21`` → ``'veintiún'``). Acepta hasta 999.999.999.999.
    """
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("Se esperaba un entero")
    if n < 0 or n > _MAXIMO:
        raise ValueError(f"Fuera de rango (0 a {_MAXIMO:,}): {n}")
    if n == 0:
        return "cero"
    millones, resto = divmod(n, 10**6)
    partes = []
    if millones == 1:
        partes.append("un millón")
    elif millones:
        partes.append(f"{_menor_que_un_millon(millones, apocope=True)} millones")
    if resto:
        partes.append(_menor_que_un_millon(resto, apocope))
    return " ".join(partes)


def pesos_en_palabras(n: int) -> str:
    """Monto en pesos en palabras.

    ``1_000_000`` → ``'un millón de pesos'``, ``21`` → ``'veintiún pesos'``, ``1`` → ``'un peso'``.
    """
    if n == 1:
        return "un peso"
    texto = numero_en_palabras(n, apocope=True)
    de = " de" if n >= 10**6 and n % 10**6 == 0 else ""
    return f"{texto}{de} pesos"
