from decimal import Decimal

import pytest

from cotiza.montos import (
    a_decimal,
    formatear_clp,
    formatear_monto,
    formatear_numero,
    formatear_uf,
    redondear,
)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (1500, Decimal("1500")),
        ("1500", Decimal("1500")),
        ("$1.500", Decimal("1500")),
        ("1.500.000", Decimal("1500000")),
        ("1.500,50", Decimal("1500.50")),
        ("12,5", Decimal("12.5")),
        ("1500.5", Decimal("1500.5")),
        (0.1, Decimal("0.1")),
    ],
)
def test_a_decimal(entrada, esperado):
    assert a_decimal(entrada) == esperado


@pytest.mark.parametrize("malo", ["", "abc", True])
def test_a_decimal_rechaza(malo):
    with pytest.raises(ValueError):
        a_decimal(malo)


def test_redondeo_comercial():
    assert redondear(Decimal("2.5")) == 3
    assert redondear(Decimal("1234.49")) == 1234
    assert redondear(Decimal("1.005"), "UF") == Decimal("1.01")


def test_formatos():
    assert formatear_numero(Decimal("1234567.5"), 2) == "1.234.567,50"
    assert formatear_numero(0) == "0"
    assert formatear_clp(1234567) == "$1.234.567"
    assert formatear_clp(-1234) == "-$1.234"
    assert formatear_uf(Decimal("1234.5")) == "UF 1.234,50"
    assert formatear_monto(1000, "clp") == "$1.000"
    assert formatear_monto(Decimal("3"), "UF") == "UF 3,00"
