import json
from datetime import date
from decimal import Decimal as D

import pytest

from cotiza.uf import UFNoDisponible, valor_uf


def _abridor(respuesta, urls):
    def abrir(url):
        urls.append(url)
        if isinstance(respuesta, Exception):
            raise respuesta
        return json.dumps(respuesta).encode()

    return abrir


def test_mindicador():
    urls = []
    resp = {"serie": [{"fecha": "2026-12-15T03:00:00.000Z", "valor": 39727.42}]}
    valor, fecha = valor_uf(date(2026, 12, 15), abrir=_abridor(resp, urls))
    assert valor == D("39727.42")
    assert fecha == date(2026, 12, 15)
    assert urls == ["https://mindicador.cl/api/uf/15-12-2026"]


def test_serie_vacia():
    with pytest.raises(UFNoDisponible, match="no tiene la UF"):
        valor_uf(date(2030, 1, 1), abrir=_abridor({"serie": []}, []))


def test_error_de_red():
    with pytest.raises(UFNoDisponible, match="no respondió"):
        valor_uf(date(2026, 12, 15), abrir=_abridor(OSError("sin red"), []))
