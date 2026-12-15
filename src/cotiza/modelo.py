"""Datos de una cotización o nota de cobro y el cálculo de sus totales."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from cotiza.montos import redondear

__all__ = ["TIPOS", "Cotizacion", "Estilo", "Item", "Parte", "Totales"]

IVA_CHILE = Decimal("19")

TIPOS = {
    "cotizacion": "Cotización",
    "nota_cobro": "Nota de cobro",
    "presupuesto": "Presupuesto",
}
MONEDAS = ("CLP", "UF")


@dataclass
class Parte:
    """Emisor o cliente."""

    nombre: str
    rut: str | None = None
    giro: str | None = None
    direccion: str | None = None
    comuna: str | None = None
    ciudad: str | None = None
    email: str | None = None
    telefono: str | None = None
    contacto: str | None = None
    web: str | None = None


@dataclass
class Item:
    """Una línea de la cotización."""

    descripcion: str
    cantidad: Decimal
    precio_unitario: Decimal
    unidad: str = ""
    descuento_pct: Decimal = Decimal(0)
    exento: bool = False
    codigo: str | None = None

    def subtotal(self, moneda: str = "CLP") -> Decimal:
        """Cantidad × precio, menos el descuento de la línea, redondeado según la moneda."""
        bruto = self.cantidad * self.precio_unitario
        return redondear(bruto * (100 - self.descuento_pct) / 100, moneda)


@dataclass
class Estilo:
    """Apariencia del PDF."""

    color: str = "#1F4E79"
    logo: str | None = None


@dataclass(frozen=True)
class Totales:
    """Totales en la moneda de la cotización."""

    moneda: str
    subtotal_afecto: Decimal
    subtotal_exento: Decimal
    descuento: Decimal
    neto: Decimal
    exento: Decimal
    iva_pct: Decimal
    iva: Decimal
    total: Decimal
    #: Total convertido a pesos cuando la cotización está en UF y se conoce el valor de la UF.
    total_clp: Decimal | None = None

    def como_dict(self) -> dict[str, str | None]:
        return {k: (None if v is None else str(v)) for k, v in self.__dict__.items()}


@dataclass
class Cotizacion:
    """Una cotización, presupuesto o nota de cobro. No es un documento tributario."""

    numero: str
    emisor: Parte
    cliente: Parte
    items: list[Item]
    fecha: date = field(default_factory=date.today)
    tipo: str = "cotizacion"
    moneda: str = "CLP"
    iva_pct: Decimal = IVA_CHILE
    descuento_pct: Decimal = Decimal(0)
    validez_dias: int | None = 15
    vencimiento: date | None = None
    condiciones: list[str] = field(default_factory=list)
    notas: str | None = None
    valor_uf: Decimal | None = None
    fecha_uf: date | None = None
    estilo: Estilo = field(default_factory=Estilo)

    @property
    def titulo(self) -> str:
        return TIPOS.get(self.tipo, self.tipo.replace("_", " ").capitalize())

    @property
    def valida_hasta(self) -> date | None:
        """Último día de validez de la oferta, si se indicó ``validez_dias``."""
        if self.validez_dias is None:
            return None
        return self.fecha + timedelta(days=self.validez_dias)

    def totales(self) -> Totales:
        """Calcula los totales al estilo chileno.

        - Los ítems exentos no pagan IVA y se suman aparte.
        - El descuento global (``descuento_pct``) se aplica a la base afecta y a la exenta.
        - El IVA se calcula sobre el neto afecto y se redondea (pesos enteros o UF con
          dos decimales).
        """
        m = self.moneda
        sub_afecto = sum((i.subtotal(m) for i in self.items if not i.exento), Decimal(0))
        sub_exento = sum((i.subtotal(m) for i in self.items if i.exento), Decimal(0))
        desc_afecto = redondear(sub_afecto * self.descuento_pct / 100, m)
        desc_exento = redondear(sub_exento * self.descuento_pct / 100, m)
        neto = sub_afecto - desc_afecto
        exento = sub_exento - desc_exento
        iva = redondear(neto * self.iva_pct / 100, m)
        total = neto + exento + iva
        total_clp = None
        if m == "UF" and self.valor_uf is not None:
            total_clp = redondear(total * self.valor_uf, "CLP")
        return Totales(
            moneda=m,
            subtotal_afecto=sub_afecto,
            subtotal_exento=sub_exento,
            descuento=desc_afecto + desc_exento,
            neto=neto,
            exento=exento,
            iva_pct=self.iva_pct,
            iva=iva,
            total=total,
            total_clp=total_clp,
        )
