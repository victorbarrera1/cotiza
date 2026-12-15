"""Lee cotizaciones desde YAML o JSON y explica con claridad qué dato está mal."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

from cotiza import rut as rutmod
from cotiza.modelo import MONEDAS, TIPOS, Cotizacion, Estilo, Item, Parte
from cotiza.montos import a_decimal

__all__ = ["DatosInvalidos", "cargar", "desde_dict"]

ResolverUF = Callable[[date], tuple[Decimal, date]]

_CAMPOS_PARTE = {
    "nombre", "rut", "giro", "direccion", "comuna", "ciudad", "email", "telefono", "contacto",
    "web",
}  # fmt: skip
_CAMPOS_ITEM = {
    "descripcion", "cantidad", "precio", "precio_unitario", "unidad", "descuento_pct", "exento",
    "codigo",
}  # fmt: skip
_CAMPOS_RAIZ = {
    "tipo", "numero", "fecha", "moneda", "iva_pct", "descuento_pct", "validez_dias",
    "vencimiento", "condiciones", "notas", "valor_uf", "fecha_uf", "emisor", "cliente", "items",
    "estilo",
}  # fmt: skip


class _CargadorYAML(yaml.SafeLoader):
    """YAML seguro que deja los decimales como texto.

    Así ``precio: 28.000`` se lee como veintiocho mil (punto de miles, como se escribe
    en Chile) y no como ``28.0``.
    """


def _decimal_como_texto(cargador: yaml.SafeLoader, nodo: yaml.ScalarNode) -> str:
    return cargador.construct_scalar(nodo)


_CargadorYAML.add_constructor("tag:yaml.org,2002:float", _decimal_como_texto)


class DatosInvalidos(ValueError):
    """Uno o más datos de la cotización no son válidos. ``errores`` los lista todos."""

    def __init__(self, errores: list[str]):
        self.errores = errores
        super().__init__("Datos inválidos:\n" + "\n".join(f"- {e}" for e in errores))


class _Lector:
    def __init__(self) -> None:
        self.errores: list[str] = []

    def error(self, ruta: str, mensaje: str) -> None:
        self.errores.append(f"{ruta}: {mensaje}")

    def desconocidos(self, datos: dict, permitidos: set[str], ruta: str) -> None:
        for clave in sorted(set(datos) - permitidos):
            self.error(f"{ruta}.{clave}" if ruta else clave, "campo desconocido")

    def texto(self, datos: dict, clave: str, ruta: str, requerido: bool = False) -> str | None:
        valor = datos.get(clave)
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            if requerido:
                self.error(ruta, "falta este dato")
            return None
        return str(valor).strip()

    def decimal(self, valor: Any, ruta: str, minimo: Decimal | None = None) -> Decimal | None:
        try:
            numero = a_decimal(valor)
        except ValueError:
            self.error(ruta, f"no es un número: {valor!r}")
            return None
        if not numero.is_finite():
            self.error(ruta, f"no es un número: {valor!r}")
            return None
        if minimo is not None and numero < minimo:
            self.error(ruta, f"debe ser mayor o igual a {minimo}")
            return None
        return numero

    def porcentaje(self, valor: Any, ruta: str) -> Decimal:
        if valor is None:
            return Decimal(0)
        numero = self.decimal(valor, ruta, Decimal(0))
        if numero is not None and numero > 100:
            self.error(ruta, "no puede ser mayor que 100")
            return Decimal(0)
        return numero if numero is not None else Decimal(0)

    def fecha(self, valor: Any, ruta: str) -> date | None:
        if valor is None:
            return None
        if isinstance(valor, date):
            return valor
        try:
            return date.fromisoformat(str(valor).strip())
        except ValueError:
            self.error(ruta, f"fecha no válida (usa AAAA-MM-DD): {valor!r}")
            return None

    def parte(self, datos: Any, ruta: str) -> Parte:
        if not isinstance(datos, dict):
            self.error(ruta, "debe ser un objeto con al menos «nombre»")
            return Parte(nombre="")
        self.desconocidos(datos, _CAMPOS_PARTE, ruta)
        valores = {c: self.texto(datos, c, f"{ruta}.{c}") for c in _CAMPOS_PARTE - {"nombre"}}
        nombre = self.texto(datos, "nombre", f"{ruta}.nombre", requerido=True) or ""
        if valores["rut"]:
            try:
                valores["rut"] = rutmod.validar(valores["rut"])
            except rutmod.RutInvalido as e:
                self.error(f"{ruta}.rut", str(e))
        return Parte(nombre=nombre, **valores)

    def item(self, datos: Any, ruta: str) -> Item | None:
        if not isinstance(datos, dict):
            self.error(ruta, "cada ítem debe ser un objeto con descripción, cantidad y precio")
            return None
        self.desconocidos(datos, _CAMPOS_ITEM, ruta)
        descripcion = self.texto(datos, "descripcion", f"{ruta}.descripcion", requerido=True)
        cantidad = self.decimal(datos.get("cantidad", 1), f"{ruta}.cantidad", Decimal(0))
        clave_precio = "precio_unitario" if "precio_unitario" in datos else "precio"
        if clave_precio not in datos:
            self.error(f"{ruta}.precio", "falta este dato")
            precio = None
        else:
            precio = self.decimal(datos[clave_precio], f"{ruta}.{clave_precio}", Decimal(0))
        descuento = self.porcentaje(datos.get("descuento_pct"), f"{ruta}.descuento_pct")
        exento = datos.get("exento", False)
        if not isinstance(exento, bool):
            self.error(f"{ruta}.exento", "debe ser true o false")
            exento = False
        if descripcion is None or cantidad is None or precio is None:
            return None
        return Item(
            descripcion=descripcion,
            cantidad=cantidad,
            precio_unitario=precio,
            unidad=self.texto(datos, "unidad", f"{ruta}.unidad") or "",
            descuento_pct=descuento,
            exento=exento,
            codigo=self.texto(datos, "codigo", f"{ruta}.codigo"),
        )


def desde_dict(
    datos: dict,
    base: Path | None = None,
    resolver_uf: ResolverUF | None = None,
) -> Cotizacion:
    """Arma una :class:`Cotizacion` desde un diccionario (el YAML o JSON ya leído).

    ``base`` es la carpeta contra la que se resuelve la ruta del logo. ``resolver_uf``
    se usa cuando ``valor_uf`` es ``auto``: recibe la fecha y devuelve ``(valor, fecha)``.
    """
    if not isinstance(datos, dict):
        raise DatosInvalidos(["el archivo debe contener un objeto (clave: valor)"])
    lec = _Lector()
    lec.desconocidos(datos, _CAMPOS_RAIZ, "")

    tipo = str(datos.get("tipo", "cotizacion")).strip().lower()
    if tipo not in TIPOS:
        lec.error("tipo", f"debe ser uno de: {', '.join(TIPOS)}")
    moneda = str(datos.get("moneda", "CLP")).strip().upper()
    if moneda not in MONEDAS:
        lec.error("moneda", f"debe ser {' o '.join(MONEDAS)}")
        moneda = "CLP"
    numero = lec.texto(datos, "numero", "numero", requerido=True) or ""
    fecha = lec.fecha(datos.get("fecha"), "fecha") or date.today()
    emisor = lec.parte(datos.get("emisor"), "emisor")
    cliente = lec.parte(datos.get("cliente"), "cliente")

    items_crudos = datos.get("items")
    items: list[Item] = []
    if not isinstance(items_crudos, list) or not items_crudos:
        lec.error("items", "debe ser una lista con al menos un ítem")
    else:
        for n, crudo in enumerate(items_crudos):
            item = lec.item(crudo, f"items[{n}]")
            if item is not None:
                items.append(item)

    iva_pct = datos.get("iva_pct", 19)
    iva = lec.porcentaje(iva_pct, "iva_pct") if iva_pct is not None else Decimal(19)
    descuento = lec.porcentaje(datos.get("descuento_pct"), "descuento_pct")

    validez = datos.get("validez_dias", 15 if tipo != "nota_cobro" else None)
    entero = isinstance(validez, int) and not isinstance(validez, bool)
    if validez is not None and (not entero or validez < 0):
        lec.error("validez_dias", "debe ser un número entero de días, 0 o más")
        validez = None
    vencimiento = lec.fecha(datos.get("vencimiento"), "vencimiento")

    condiciones = datos.get("condiciones") or []
    if isinstance(condiciones, str):
        condiciones = [linea for linea in condiciones.splitlines() if linea.strip()]
    elif not isinstance(condiciones, list):
        lec.error("condiciones", "debe ser un texto o una lista de textos")
        condiciones = []
    condiciones = [str(c).strip() for c in condiciones]

    valor_uf = None
    fecha_uf = lec.fecha(datos.get("fecha_uf"), "fecha_uf")
    crudo_uf = datos.get("valor_uf")
    if isinstance(crudo_uf, str) and crudo_uf.strip().lower() == "auto":
        if resolver_uf is None:
            lec.error("valor_uf", "«auto» necesita consultar la UF (usa la opción --uf-hoy)")
        else:
            try:
                valor_uf, fecha_uf = resolver_uf(fecha_uf or fecha)
            except Exception as e:  # noqa: BLE001 - se informa como dato inválido
                lec.error("valor_uf", f"no pude obtener la UF: {e}")
    elif crudo_uf is not None:
        valor_uf = lec.decimal(crudo_uf, "valor_uf", Decimal("0.01"))

    estilo_crudo = datos.get("estilo") or {}
    estilo = Estilo()
    if not isinstance(estilo_crudo, dict):
        lec.error("estilo", "debe ser un objeto con «color» y/o «logo»")
    else:
        lec.desconocidos(estilo_crudo, {"color", "logo"}, "estilo")
        color = lec.texto(estilo_crudo, "color", "estilo.color")
        if color:
            if not _es_color(color):
                lec.error("estilo.color", f"usa un color hexadecimal como #1F4E79: {color!r}")
            else:
                estilo.color = color
        logo = lec.texto(estilo_crudo, "logo", "estilo.logo")
        if logo:
            ruta_logo = Path(logo).expanduser()
            if base is not None and not ruta_logo.is_absolute():
                ruta_logo = base / ruta_logo
            if not ruta_logo.is_file():
                lec.error("estilo.logo", f"no encontré el archivo {str(ruta_logo)!r}")
            else:
                estilo.logo = str(ruta_logo)

    if lec.errores:
        raise DatosInvalidos(lec.errores)
    return Cotizacion(
        numero=numero,
        emisor=emisor,
        cliente=cliente,
        items=items,
        fecha=fecha,
        tipo=tipo,
        moneda=moneda,
        iva_pct=iva,
        descuento_pct=descuento,
        validez_dias=validez,
        vencimiento=vencimiento,
        condiciones=condiciones,
        notas=lec.texto(datos, "notas", "notas"),
        valor_uf=valor_uf,
        fecha_uf=fecha_uf,
        estilo=estilo,
    )


def _es_color(texto: str) -> bool:
    t = texto.lstrip("#")
    return len(t) == 6 and all(c in "0123456789abcdefABCDEF" for c in t)


def cargar(ruta: str | Path, resolver_uf: ResolverUF | None = None) -> Cotizacion:
    """Lee un archivo ``.yaml``, ``.yml`` o ``.json`` y devuelve la cotización validada."""
    ruta = Path(ruta)
    texto = ruta.read_text(encoding="utf-8")
    try:
        if ruta.suffix.lower() == ".json":
            datos = json.loads(texto, parse_float=Decimal)
        else:
            datos = yaml.load(texto, Loader=_CargadorYAML)  # noqa: S506 - deriva de SafeLoader
    except (json.JSONDecodeError, yaml.YAMLError) as e:
        raise DatosInvalidos([f"{ruta.name}: no se pudo leer ({e.__class__.__name__}): {e}"]) from e
    return desde_dict(datos, base=ruta.parent, resolver_uf=resolver_uf)
