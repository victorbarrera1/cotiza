import io
from datetime import date
from decimal import Decimal as D

from pypdf import PdfReader

from cotiza.modelo import Cotizacion, Estilo, Item, Parte
from cotiza.pdf import fecha_larga, generar_pdf, guardar_pdf


def _texto(pdf: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def _cot(**kw):
    datos = dict(
        numero="2026-042",
        emisor=Parte("Estudio Ñandú SpA", rut="11.111.111-1", giro="Software", email="a@b.cl"),
        cliente=Parte("Cliente “Comillas” Ltda.", rut="22.222.222-2", contacto="María José"),
        items=[
            Item("Desarrollo", D(10), D(25000), unidad="horas", descuento_pct=D(10)),
            Item("Dominio", D(1), D(10950), exento=True, codigo="DOM-1"),
        ],
        fecha=date(2026, 12, 15),
        condiciones=["Pago 50% al aceptar"],
        notas="Gracias por preferirnos",
    )
    datos.update(kw)
    return Cotizacion(**datos)


def test_pdf_valido_con_los_datos():
    pdf = generar_pdf(_cot())
    assert pdf.startswith(b"%PDF")
    texto = _texto(pdf)
    for esperado in [
        "COTIZACIÓN",
        "N° 2026-042",
        "R.U.T.: 11.111.111-1",
        "Estudio Ñandú SpA",
        'Cliente "Comillas" Ltda.',
        "15 de diciembre de 2026",
        "30 de diciembre de 2026",
        "[DOM-1] Dominio (exento)",
        "$225.000",
        "10%",
        "IVA (19%)",
        "$278.700",
        "Son: Doscientos setenta y ocho mil setecientos pesos.",
        "Pago 50% al aceptar",
        "Gracias por preferirnos",
        "no tiene validez tributaria",
    ]:
        assert esperado in texto, esperado


def test_nota_de_cobro_en_uf():
    cot = _cot(
        tipo="nota_cobro",
        moneda="UF",
        items=[Item("Arriendo", D(1), D("18.5"))],
        valor_uf=D("39727.42"),
        fecha_uf=date(2026, 12, 15),
        validez_dias=None,
        vencimiento=date(2027, 1, 5),
    )
    texto = _texto(generar_pdf(cot))
    assert "NOTA DE COBRO" in texto
    assert "Vencimiento: 5 de enero de 2027" in texto
    assert "UF 22,02" in texto
    assert "Equivalente en pesos: $874.798" in texto
    assert "Son:" not in texto


def test_muchos_items_paginan(tmp_path):
    items = [Item(f"Producto número {n}", D(1), D(1000)) for n in range(80)]
    ruta = guardar_pdf(_cot(items=items, estilo=Estilo(color="#AA0000")), tmp_path / "a" / "c.pdf")
    lector = PdfReader(ruta)
    assert len(lector.pages) >= 2
    assert "Página 2 de" in lector.pages[1].extract_text()


def test_logo(tmp_path):
    import base64

    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    )
    (tmp_path / "logo.png").write_bytes(png)
    pdf = generar_pdf(_cot(estilo=Estilo(logo=str(tmp_path / "logo.png"))))
    assert PdfReader(io.BytesIO(pdf)).pages[0].images


def test_fecha_larga():
    assert fecha_larga(date(2027, 1, 5)) == "5 de enero de 2027"
