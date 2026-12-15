"""Dibuja la cotización en un PDF A4 con fpdf2."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

from cotiza import __version__
from cotiza.modelo import Cotizacion, Parte
from cotiza.montos import formatear_clp, formatear_monto, formatear_numero
from cotiza.palabras import pesos_en_palabras

__all__ = ["fecha_larga", "generar_pdf", "guardar_pdf"]

_MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
    "octubre", "noviembre", "diciembre",
]  # fmt: skip
_REEMPLAZOS = str.maketrans(
    {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "…": "...", " ": " "}
)
AVISO = (
    "Este documento no es una factura ni una boleta y no tiene validez tributaria. "
    "Para cobrar con IVA se debe emitir el documento tributario electrónico en el SII."
)
GRIS = (90, 90, 90)
NEGRO = (25, 25, 25)


def fecha_larga(f: date) -> str:
    """``date(2026, 12, 15)`` → ``'15 de diciembre de 2026'``."""
    return f"{f.day} de {_MESES[f.month - 1]} de {f.year}"


def _t(texto: object) -> str:
    """Deja el texto en Latin-1, que es lo que soportan las fuentes base del PDF."""
    limpio = str(texto).translate(_REEMPLAZOS)
    return limpio.encode("latin-1", "replace").decode("latin-1")


def _rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _claro(rgb: tuple[int, int, int], cuanto: float = 0.9) -> tuple[int, int, int]:
    r, g, b = rgb
    return tuple(round(v + (255 - v) * cuanto) for v in (r, g, b))  # type: ignore[return-value]


def _cantidad(c: Decimal) -> str:
    return formatear_numero(c, 0 if c == c.to_integral_value() else 2)


class _Documento(FPDF):
    def __init__(self, cot: Cotizacion):
        super().__init__(format="A4", unit="mm")
        self.cot = cot
        self.color = _rgb(cot.estilo.color)
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(True, margin=22)
        self.alias_nb_pages()
        self.set_title(_t(f"{cot.titulo} N° {cot.numero}"))
        self.set_author(_t(cot.emisor.nombre))
        self.set_creator(f"cotiza {__version__}")
        self.set_creation_date(datetime.combine(cot.fecha, datetime.min.time(), timezone.utc))

    def footer(self) -> None:
        self.set_y(-17)
        self.set_draw_color(*_claro(self.color, 0.5))
        self.line(15, self.get_y(), 195, self.get_y())
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*GRIS)
        self.multi_cell(150, 3.2, _t(AVISO), align="L", new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.cell(0, 3.2, f"Página {self.page_no()} de {{nb}}", align="R")


def _encabezado(pdf: _Documento) -> None:
    cot, emisor = pdf.cot, pdf.cot.emisor
    y0 = pdf.get_y()
    if cot.estilo.logo:
        pdf.image(cot.estilo.logo, x=15, y=y0, h=16)
        pdf.set_y(y0 + 18)
    pdf.set_text_color(*pdf.color)
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(108, 6.5, _t(emisor.nombre), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*NEGRO)
    pdf.set_font("Helvetica", "", 8.5)
    for linea in _lineas_parte(emisor):
        pdf.multi_cell(108, 4.2, _t(linea), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    y_izq = pdf.get_y()

    # Recuadro con el tipo y número, al estilo de los documentos chilenos.
    pdf.set_draw_color(*pdf.color)
    pdf.set_line_width(0.6)
    pdf.set_text_color(*pdf.color)
    alto = 24 if emisor.rut else 18
    pdf.rect(130, y0, 65, alto)
    pdf.set_xy(130, y0 + 3)
    if emisor.rut:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(65, 5.5, _t(f"R.U.T.: {emisor.rut}"), align="C", new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(65, 6.5, _t(cot.titulo.upper()), align="C", new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(65, 5.5, _t(f"N° {cot.numero}"), align="C", new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_line_width(0.2)
    pdf.set_xy(130, y0 + alto + 1)
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(*GRIS)
    pdf.cell(65, 4, "Documento no tributario", align="C")

    pdf.set_y(max(y_izq, y0 + alto + 6) + 3)
    pdf.set_text_color(*NEGRO)
    pdf.set_font("Helvetica", "", 9)
    fechas = [f"Fecha: {fecha_larga(cot.fecha)}"]
    if cot.valida_hasta and cot.tipo != "nota_cobro":
        fechas.append(f"Válida hasta: {fecha_larga(cot.valida_hasta)}")
    if cot.vencimiento:
        fechas.append(f"Vencimiento: {fecha_larga(cot.vencimiento)}")
    pdf.cell(0, 5, _t("     ".join(fechas)), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)


def _lineas_parte(p: Parte) -> list[str]:
    lineas = []
    if p.rut:
        lineas.append(f"RUT: {p.rut}")
    if p.giro:
        lineas.append(f"Giro: {p.giro}")
    lugar = ", ".join(x for x in (p.direccion, p.comuna, p.ciudad) if x)
    if lugar:
        lineas.append(lugar)
    contacto = " · ".join(x for x in (p.email, p.telefono, p.web) if x)
    if contacto:
        lineas.append(contacto.replace("·", "-"))
    return lineas


def _cliente(pdf: _Documento) -> None:
    c = pdf.cot.cliente
    campos = [("Señor(es)", c.nombre), ("RUT", c.rut), ("Giro", c.giro), ("Contacto", c.contacto)]
    lugar = ", ".join(x for x in (c.direccion, c.comuna, c.ciudad) if x)
    campos += [("Dirección", lugar), ("Email", c.email), ("Teléfono", c.telefono)]
    campos = [(k, v) for k, v in campos if v]
    pdf.set_fill_color(*_claro(pdf.color, 0.92))
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*pdf.color)
    pdf.cell(0, 6, "  CLIENTE", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*NEGRO)
    for etiqueta, valor in campos:
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(24, 4.8, _t(f"  {etiqueta}:"))
        pdf.set_font("Helvetica", "", 8.5)
        pdf.multi_cell(0, 4.8, _t(valor), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)


def _tabla(pdf: _Documento) -> None:
    cot, m = pdf.cot, pdf.cot.moneda
    con_unidad = any(i.unidad for i in cot.items)
    con_desc = any(i.descuento_pct for i in cot.items)
    columnas = [("Cant.", 15, "R")]
    if con_unidad:
        columnas.append(("Unidad", 17, "L"))
    columnas.append(("Descripción", 0, "L"))
    columnas.append(("P. unitario", 28, "R"))
    if con_desc:
        columnas.append(("Desc.", 14, "R"))
    columnas.append(("Subtotal", 30, "R"))
    fijo = sum(w for _, w, _ in columnas)
    anchos = [w or 180 - fijo for _, w, _ in columnas]

    cabecera = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=pdf.color)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_draw_color(*_claro(pdf.color, 0.6))
    with pdf.table(
        col_widths=anchos,
        width=180,
        text_align=tuple(a for _, _, a in columnas),
        headings_style=cabecera,
        line_height=4.6,
        padding=(1.6, 1.8),
        borders_layout="HORIZONTAL_LINES",
        cell_fill_color=_claro(pdf.color, 0.96),
        cell_fill_mode="ROWS",
    ) as tabla:
        fila = tabla.row()
        for nombre, _, _ in columnas:
            fila.cell(_t(nombre))
        for item in cot.items:
            fila = tabla.row()
            fila.cell(_cantidad(item.cantidad))
            if con_unidad:
                fila.cell(_t(item.unidad))
            descripcion = item.descripcion
            if item.codigo:
                descripcion = f"[{item.codigo}] {descripcion}"
            if item.exento:
                descripcion += " (exento)"
            fila.cell(_t(descripcion))
            fila.cell(_t(formatear_monto(item.precio_unitario, m)))
            if con_desc:
                pct = item.descuento_pct
                fila.cell(f"{formatear_numero(pct, 0)}%" if pct else "")
            fila.cell(_t(formatear_monto(item.subtotal(m), m)))
    pdf.ln(3)


def _totales(pdf: _Documento) -> None:
    cot = pdf.cot
    t = cot.totales()
    m = t.moneda
    filas: list[tuple[str, str]] = []
    if t.descuento:
        filas.append(("Subtotal", formatear_monto(t.subtotal_afecto + t.subtotal_exento, m)))
        desc = f"Descuento ({formatear_numero(cot.descuento_pct, 0)}%)" if cot.descuento_pct else ""
        filas.append((desc or "Descuento", "-" + formatear_monto(t.descuento, m)))
    filas.append(("Monto neto", formatear_monto(t.neto, m)))
    if t.exento:
        filas.append(("Monto exento", formatear_monto(t.exento, m)))
    filas.append((f"IVA ({formatear_numero(t.iva_pct, 0)}%)", formatear_monto(t.iva, m)))

    if pdf.get_y() > 240:
        pdf.add_page()
    x = 115
    pdf.set_font("Helvetica", "", 9)
    for etiqueta, valor in filas:
        pdf.set_x(x)
        pdf.cell(45, 5.5, _t(etiqueta))
        pdf.cell(35, 5.5, _t(valor), align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(x)
    pdf.set_fill_color(*pdf.color)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.cell(45, 7.5, " TOTAL", fill=True)
    total = _t(formatear_monto(t.total, m)) + " "
    pdf.cell(35, 7.5, total, fill=True, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*NEGRO)
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 8.5)
    if t.total_clp is not None and cot.valor_uf is not None:
        dia = f" del {cot.fecha_uf:%d-%m-%Y}" if cot.fecha_uf else ""
        uf = formatear_numero(cot.valor_uf, 2)
        texto = f"Equivalente en pesos: {formatear_clp(t.total_clp)} (UF a ${uf}{dia})."
        pdf.multi_cell(0, 4.5, _t(texto), align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if m == "CLP":
        palabras = pesos_en_palabras(int(t.total))
        pdf.set_font("Helvetica", "I", 8.5)
        son = _t(f"Son: {palabras[0].upper()}{palabras[1:]}.")
        pdf.multi_cell(0, 4.5, son, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)


def _anexos(pdf: _Documento) -> None:
    cot = pdf.cot
    if cot.condiciones:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*pdf.color)
        pdf.cell(0, 5.5, "Condiciones", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(*NEGRO)
        pdf.set_font("Helvetica", "", 8.5)
        for condicion in cot.condiciones:
            pdf.cell(4, 4.6, "-")
            pdf.multi_cell(0, 4.6, _t(condicion), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2)
    if cot.notas:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*pdf.color)
        pdf.cell(0, 5.5, "Notas", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(*NEGRO)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.multi_cell(0, 4.6, _t(cot.notas), new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def generar_pdf(cot: Cotizacion) -> bytes:
    """Devuelve el PDF de la cotización como bytes."""
    pdf = _Documento(cot)
    pdf.add_page()
    _encabezado(pdf)
    _cliente(pdf)
    _tabla(pdf)
    _totales(pdf)
    _anexos(pdf)
    return bytes(pdf.output())


def guardar_pdf(cot: Cotizacion, ruta: str | Path) -> Path:
    """Escribe el PDF en ``ruta`` (crea la carpeta si falta) y devuelve la ruta."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(generar_pdf(cot))
    return ruta
