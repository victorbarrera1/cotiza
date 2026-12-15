import json
from datetime import date
from decimal import Decimal as D

import pytest

from cotiza.carga import DatosInvalidos, cargar, desde_dict

BASE = {
    "numero": "2026-001",
    "fecha": "2026-12-15",
    "emisor": {"nombre": "Kiza SpA", "rut": "760864285"},
    "cliente": {"nombre": "Farmacia Ejemplo"},
    "items": [{"descripcion": "Desarrollo web", "cantidad": 10, "precio": "25.000"}],
}


def test_minimo_valido():
    cot = desde_dict(BASE)
    assert cot.emisor.rut == "76.086.428-5"
    assert cot.fecha == date(2026, 12, 15)
    assert cot.items[0].precio_unitario == 25000
    assert cot.validez_dias == 15
    assert cot.totales().total == 297500


def test_reune_todos_los_errores():
    datos = {
        **BASE,
        "moneda": "USD",
        "tipo": "boleta",
        "emisor": {"nombre": "X", "rut": "12.345.678-9"},
        "items": [{"descripcion": "A", "cantidad": -1, "precio": "abc"}, "texto suelto"],
        "colr": "rojo",
    }
    with pytest.raises(DatosInvalidos) as e:
        desde_dict(datos)
    errores = "\n".join(e.value.errores)
    assert "moneda" in errores
    assert "tipo" in errores
    assert "emisor.rut" in errores and "debería ser 5" in errores
    assert "items[0].cantidad" in errores
    assert "items[0].precio" in errores
    assert "items[1]" in errores
    assert "colr: campo desconocido" in errores


def test_faltan_datos_obligatorios():
    with pytest.raises(DatosInvalidos) as e:
        desde_dict({"emisor": {}, "cliente": {"nombre": "C"}})
    errores = e.value.errores
    assert "numero: falta este dato" in errores
    assert "emisor.nombre: falta este dato" in errores
    assert any(x.startswith("items:") for x in errores)


def test_uf_auto_usa_el_resolver():
    datos = {**BASE, "moneda": "uf", "valor_uf": "auto"}
    llamadas = []

    def resolver(f):
        llamadas.append(f)
        return D("39727.42"), f

    cot = desde_dict(datos, resolver_uf=resolver)
    assert cot.moneda == "UF"
    assert cot.valor_uf == D("39727.42")
    assert llamadas == [date(2026, 12, 15)]


def test_uf_auto_sin_resolver_explica_que_hacer():
    with pytest.raises(DatosInvalidos, match="--uf-hoy"):
        desde_dict({**BASE, "valor_uf": "auto"})


def test_nota_de_cobro_sin_validez_y_condiciones_en_texto():
    cot = desde_dict(
        {**BASE, "tipo": "nota_cobro", "condiciones": "Pago a 30 días\n\nTransferencia"}
    )
    assert cot.validez_dias is None
    assert cot.condiciones == ["Pago a 30 días", "Transferencia"]


def test_logo_relativo_al_archivo(tmp_path):
    (tmp_path / "logo.png").write_bytes(b"x")
    cot = desde_dict({**BASE, "estilo": {"logo": "logo.png", "color": "#aa0000"}}, base=tmp_path)
    assert cot.estilo.logo == str(tmp_path / "logo.png")
    assert cot.estilo.color == "#aa0000"
    with pytest.raises(DatosInvalidos, match="estilo.logo"):
        desde_dict({**BASE, "estilo": {"logo": "no-existe.png"}}, base=tmp_path)


def test_cargar_yaml_y_json(tmp_path):
    yaml_ok = tmp_path / "c.yaml"
    yaml_ok.write_text(
        "numero: 7\nfecha: 2026-12-01\nemisor: {nombre: E}\ncliente: {nombre: C}\n"
        "items:\n  - {descripcion: Hora, precio: 1000, exento: true}\n",
        encoding="utf-8",
    )
    cot = cargar(yaml_ok)
    assert cot.numero == "7"
    assert cot.totales().exento == 1000

    json_ok = tmp_path / "c.json"
    json_ok.write_text(json.dumps(BASE), encoding="utf-8")
    assert cargar(json_ok).numero == "2026-001"

    roto = tmp_path / "roto.yaml"
    roto.write_text("items: [", encoding="utf-8")
    with pytest.raises(DatosInvalidos, match="no se pudo leer"):
        cargar(roto)


def test_punto_de_miles_en_yaml(tmp_path):
    archivo = tmp_path / "c.yaml"
    archivo.write_text(
        "numero: 1\nemisor: {nombre: E}\ncliente: {nombre: C}\nvalor_uf: 39727.42\n"
        "items:\n"
        "  - {descripcion: A, cantidad: 1.5, precio: 28.000}\n"
        "  - {descripcion: B, precio: 1.200.000}\n"
        "  - descripcion: C\n"
        "    precio: 18,5\n",
        encoding="utf-8",
    )
    cot = cargar(archivo)
    assert [i.precio_unitario for i in cot.items] == [D(28000), D(1200000), D("18.5")]
    assert cot.items[0].cantidad == D("1.5")
    assert cot.valor_uf == D("39727.42")


def test_json_decimales_exactos(tmp_path):
    archivo = tmp_path / "c.json"
    archivo.write_text(json.dumps({**BASE, "valor_uf": 39727.42}), encoding="utf-8")
    assert cargar(archivo).valor_uf == D("39727.42")
