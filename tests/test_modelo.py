from datetime import date
from decimal import Decimal as D

from cotiza.modelo import Cotizacion, Item, Parte


def _cot(items, **kw):
    return Cotizacion(
        numero="1",
        emisor=Parte("Emisor SpA", rut="76.086.428-5"),
        cliente=Parte("Cliente Ltda."),
        items=items,
        fecha=date(2026, 12, 15),
        **kw,
    )


def test_iva_sobre_neto_afecto():
    t = _cot([Item("Servicio", D(2), D(50000)), Item("Instalación", D(1), D(25000))]).totales()
    assert t.neto == 125000
    assert t.iva == 23750
    assert t.total == 148750
    assert t.exento == 0


def test_exentos_no_pagan_iva():
    t = _cot([Item("Afecto", D(1), D(10000)), Item("Exento", D(1), D(5000), exento=True)]).totales()
    assert t.neto == 10000
    assert t.exento == 5000
    assert t.iva == 1900
    assert t.total == 16900


def test_descuento_por_linea_y_global():
    items = [Item("A", D(3), D(3333), descuento_pct=D(10))]  # 9999 * 0,9 = 8999,1 → 8999
    t = _cot(items, descuento_pct=D(5)).totales()
    assert t.subtotal_afecto == 8999
    assert t.descuento == 450  # 449,95 → 450
    assert t.neto == 8549
    assert t.iva == 1624  # 1624,31
    assert t.total == 10173


def test_redondeo_del_iva_en_pesos():
    t = _cot([Item("A", D(1), D(1250))]).totales()  # IVA 237,5 → 238
    assert t.iva == 238


def test_cotizacion_en_uf_con_equivalente_en_pesos():
    cot = _cot([Item("Arriendo", D(1), D("12.5"))], moneda="UF", valor_uf=D("39727.42"))
    t = cot.totales()
    assert t.neto == D("12.50")
    assert t.iva == D("2.38")  # 2,375 → 2,38
    assert t.total == D("14.88")
    assert t.total_clp == 591144  # 14,88 × 39.727,42 = 591.144,01


def test_uf_sin_valor_no_convierte():
    t = _cot([Item("A", D(1), D(1))], moneda="UF").totales()
    assert t.total_clp is None


def test_validez_y_titulo():
    cot = _cot([], validez_dias=30, tipo="nota_cobro")
    assert cot.valida_hasta == date(2027, 1, 14)
    assert cot.titulo == "Nota de cobro"
    assert _cot([], validez_dias=None).valida_hasta is None


def test_sin_items_todo_cero():
    t = _cot([]).totales()
    assert t.total == 0
    assert t.como_dict()["total"] == "0"
