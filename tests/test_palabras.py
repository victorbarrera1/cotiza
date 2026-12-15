import pytest

from cotiza.palabras import numero_en_palabras, pesos_en_palabras


@pytest.mark.parametrize(
    ("n", "texto"),
    [
        (0, "cero"),
        (16, "dieciséis"),
        (21, "veintiuno"),
        (45, "cuarenta y cinco"),
        (100, "cien"),
        (101, "ciento uno"),
        (515, "quinientos quince"),
        (1000, "mil"),
        (1001, "mil uno"),
        (21000, "veintiún mil"),
        (31_000, "treinta y un mil"),
        (100_000, "cien mil"),
        (1_000_000, "un millón"),
        (2_500_300, "dos millones quinientos mil trescientos"),
        (1_000_000_000, "mil millones"),
        (21_000_000, "veintiún millones"),
    ],
)
def test_numero_en_palabras(n, texto):
    assert numero_en_palabras(n) == texto


@pytest.mark.parametrize(
    ("n", "texto"),
    [
        (1, "un peso"),
        (21, "veintiún pesos"),
        (41, "cuarenta y un pesos"),
        (1_000_000, "un millón de pesos"),
        (3_000_000, "tres millones de pesos"),
        (1_190_000, "un millón ciento noventa mil pesos"),
    ],
)
def test_pesos_en_palabras(n, texto):
    assert pesos_en_palabras(n) == texto


@pytest.mark.parametrize("malo", [-1, 10**12])
def test_fuera_de_rango(malo):
    with pytest.raises(ValueError):
        numero_en_palabras(malo)


def test_solo_enteros():
    with pytest.raises(TypeError):
        numero_en_palabras(1.5)
