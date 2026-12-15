from datetime import date

import pytest

from cotiza.plantilla import plantilla


@pytest.mark.parametrize("tipo", ["cotizacion", "presupuesto", "nota_cobro"])
def test_plantilla_tiene_los_datos(tipo):
    texto = plantilla(tipo, "CLP", archivo="x.yaml", hoy=date(2026, 12, 15))
    assert f"tipo: {tipo}" in texto
    assert "cotiza pdf x.yaml" in texto
    assert 'numero: "2026-001"' in texto


def test_nota_de_cobro_vence_en_30_dias():
    texto = plantilla("nota_cobro", hoy=date(2026, 12, 15))
    assert "vencimiento: 2027-01-14" in texto
    assert "validez_dias" not in texto


def test_plantilla_en_uf():
    assert "valor_uf: auto" in plantilla(moneda="UF")


def test_plantilla_en_uf_indica_la_opcion_uf_hoy():
    assert "cotiza pdf x.yaml --uf-hoy" in plantilla(moneda="UF", archivo="x.yaml")
    assert "--uf-hoy" not in plantilla(moneda="CLP", archivo="x.yaml").splitlines()[1]
