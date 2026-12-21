import pytest

from cotiza.rut import RutInvalido, calcular_dv, es_valido, formatear, limpiar, validar


@pytest.mark.parametrize(
    ("cuerpo", "dv"),
    [(12345678, "5"), ("11111111", "1"), (76086428, "5"), (11111112, "K"), (9868503, "0")],
)
def test_calcular_dv(cuerpo, dv):
    assert calcular_dv(cuerpo) == dv


def test_calcular_dv_rechaza_letras():
    with pytest.raises(RutInvalido):
        calcular_dv("12a45")


@pytest.mark.parametrize("rut", ["12.345.678-5", "12345678-5", "123456785", " 11.111.112-k "])
def test_es_valido(rut):
    assert es_valido(rut)


@pytest.mark.parametrize("rut", ["12.345.678-9", "", "abc", "0-0", "1234567890123-1"])
def test_no_es_valido(rut):
    assert not es_valido(rut)


def test_limpiar_y_formatear():
    assert limpiar("11.111.112-k") == "11111112K"
    assert formatear("123456785") == "12.345.678-5"
    assert formatear("123456785", puntos=False) == "12345678-5"
    assert formatear("076086428-5") == "76.086.428-5"


def test_validar_entrega_el_dv_correcto():
    assert validar("76086428-5") == "76.086.428-5"
    with pytest.raises(RutInvalido, match="debería ser 5"):
        validar("12.345.678-9")
