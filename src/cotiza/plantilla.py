"""Plantilla YAML que crea ``cotiza nueva``."""

from __future__ import annotations

from datetime import date, timedelta

__all__ = ["plantilla"]

_PLANTILLA = """\
# {titulo} creada con cotiza. Edita los datos y genera el PDF con:
#   cotiza pdf {archivo}{opcion_uf}
# Montos: usa punto de miles y coma decimal, como en Chile (1.200.000 o 18,5).
tipo: {tipo}          # cotizacion, presupuesto o nota_cobro
numero: "{anio}-001"
fecha: {hoy}
moneda: {moneda}            # CLP o UF
{validez}
emisor:
  nombre: Tu Empresa SpA
  rut: 11.111.111-1     # cámbialo por tu RUT
  giro: Servicios informáticos
  direccion: Calle 123
  comuna: Santiago
  email: hola@tuempresa.cl
  telefono: +56 9 0000 0000

cliente:
  nombre: Cliente Ltda.
  rut: 22.222.222-2
  contacto: Nombre de contacto
  email: cliente@ejemplo.cl

items:
  - descripcion: Servicio principal
    cantidad: 1
    unidad: proyecto
    precio: {precio_1}
  - descripcion: Horas de soporte
    cantidad: 10
    unidad: horas
    precio: {precio_2}
    descuento_pct: 10    # opcional
  # - descripcion: Ítem sin IVA
  #   precio: 10.000
  #   exento: true

condiciones:
  - "Forma de pago: 50% al aceptar y 50% contra entrega."
  - "Plazo de entrega: a convenir."

notas: Gracias por tu preferencia.

estilo:
  color: "#1F4E79"       # color principal en hexadecimal
  # logo: logo.png       # PNG o JPG, ruta relativa a este archivo
"""


def plantilla(tipo: str = "cotizacion", moneda: str = "CLP", archivo: str = "cotizacion.yaml",
              hoy: date | None = None) -> str:  # fmt: skip
    """Texto YAML listo para editar."""
    hoy = hoy or date.today()
    titulos = {
        "cotizacion": "Cotización",
        "presupuesto": "Presupuesto",
        "nota_cobro": "Nota de cobro",
    }
    if tipo == "nota_cobro":
        vence = hoy + timedelta(days=30)
        validez = f"vencimiento: {vence.isoformat()}  # fecha límite de pago\n"
    else:
        validez = "validez_dias: 15\n"
    if moneda == "UF":
        validez += "valor_uf: auto          # se consulta al generar con --uf-hoy\n"
        precios = ("25,5", "0,8")
    else:
        precios = ("1.200.000", "25.000")
    return _PLANTILLA.format(
        titulo=titulos.get(tipo, "Cotización"),
        archivo=archivo,
        tipo=tipo,
        anio=hoy.year,
        hoy=hoy.isoformat(),
        moneda=moneda,
        validez=validez,
        precio_1=precios[0],
        precio_2=precios[1],
        opcion_uf=" --uf-hoy" if moneda == "UF" else "",
    )
