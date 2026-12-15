"""Línea de comandos: ``cotiza nueva``, ``cotiza pdf``, ``cotiza revisar`` y ``cotiza rut``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cotiza import __version__
from cotiza import rut as rutmod
from cotiza.carga import DatosInvalidos, cargar
from cotiza.modelo import TIPOS, Cotizacion
from cotiza.montos import formatear_clp, formatear_monto, formatear_numero
from cotiza.pdf import guardar_pdf
from cotiza.plantilla import plantilla
from cotiza.uf import UFNoDisponible, valor_uf

__all__ = ["main"]


def _error(mensaje: str) -> int:
    print(f"cotiza: {mensaje}", file=sys.stderr)
    return 1


def _cargar(archivo: str, uf_hoy: bool) -> Cotizacion:
    ruta = Path(archivo)
    if not ruta.is_file():
        raise DatosInvalidos([f"no existe el archivo {archivo!r}"])
    cot = cargar(ruta, resolver_uf=valor_uf if uf_hoy else None)
    if uf_hoy and cot.moneda == "UF" and cot.valor_uf is None:
        try:
            cot.valor_uf, cot.fecha_uf = valor_uf(cot.fecha)
        except UFNoDisponible as e:
            raise DatosInvalidos([f"valor_uf: no pude obtener la UF: {e}"]) from e
    return cot


def _nueva(args: argparse.Namespace) -> int:
    destino = Path(args.archivo)
    if destino.exists() and not args.forzar:
        return _error(f"{destino} ya existe; usa --forzar para reemplazarlo")
    texto = plantilla(args.tipo, args.moneda.upper(), archivo=destino.name)
    destino.write_text(texto, encoding="utf-8")
    opcion_uf = " --uf-hoy" if args.moneda.upper() == "UF" else ""
    print(f"Listo: {destino}. Edítalo y luego ejecuta: cotiza pdf {destino}{opcion_uf}")
    return 0


def _pdf(args: argparse.Namespace) -> int:
    cot = _cargar(args.archivo, args.uf_hoy)
    salida = Path(args.salida) if args.salida else Path(args.archivo).with_suffix(".pdf")
    guardar_pdf(cot, salida)
    t = cot.totales()
    print(f"{cot.titulo} N° {cot.numero}: total {formatear_monto(t.total, t.moneda)} -> {salida}")
    return 0


def _revisar(args: argparse.Namespace) -> int:
    cot = _cargar(args.archivo, args.uf_hoy)
    t = cot.totales()
    if args.json:
        datos = {"tipo": cot.tipo, "numero": cot.numero, "fecha": cot.fecha.isoformat()}
        datos.update(t.como_dict())
        print(json.dumps(datos, ensure_ascii=False, indent=2))
        return 0
    m = t.moneda
    print(f"{cot.titulo} N° {cot.numero} — {cot.cliente.nombre}")
    print(f"{len(cot.items)} ítem(s), moneda {m}")
    filas = []
    if t.descuento:
        filas.append(("Descuento", "-" + formatear_monto(t.descuento, m)))
    filas.append(("Neto", formatear_monto(t.neto, m)))
    if t.exento:
        filas.append(("Exento", formatear_monto(t.exento, m)))
    filas.append((f"IVA {formatear_numero(t.iva_pct, 0)}%", formatear_monto(t.iva, m)))
    filas.append(("Total", formatear_monto(t.total, m)))
    if t.total_clp is not None:
        filas.append(("Total en pesos", formatear_clp(t.total_clp)))
    ancho = max(len(v) for _, v in filas)
    for etiqueta, valor in filas:
        print(f"  {etiqueta:<16}{valor:>{ancho}}")
    return 0


def _rut(args: argparse.Namespace) -> int:
    codigo = 0
    for texto in args.ruts:
        try:
            print(rutmod.validar(texto, puntos=not args.sin_puntos))
        except rutmod.RutInvalido as e:
            print(f"cotiza: {e}", file=sys.stderr)
            codigo = 1
    return codigo


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cotiza",
        description="Cotizaciones y notas de cobro chilenas en PDF desde YAML o JSON.",
        epilog="No emite documentos tributarios: para facturar usa el SII o tu sistema de DTE.",
    )
    p.add_argument("--version", action="version", version=f"cotiza {__version__}")
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")

    n = sub.add_parser("nueva", help="crea un YAML de ejemplo para editar")
    n.add_argument("archivo", nargs="?", default="cotizacion.yaml")
    n.add_argument("--tipo", choices=list(TIPOS), default="cotizacion")
    n.add_argument("--moneda", choices=["CLP", "UF", "clp", "uf"], default="CLP")
    n.add_argument("--forzar", action="store_true", help="reemplaza el archivo si existe")
    n.set_defaults(funcion=_nueva)

    g = sub.add_parser("pdf", help="genera el PDF de una cotización")
    g.add_argument("archivo", help="archivo .yaml, .yml o .json")
    g.add_argument("-o", "--salida", help="ruta del PDF (por defecto, junto al archivo)")
    g.add_argument("--uf-hoy", action="store_true", help="consulta el valor de la UF en internet")
    g.set_defaults(funcion=_pdf)

    r = sub.add_parser("revisar", help="valida el archivo y muestra los totales")
    r.add_argument("archivo")
    r.add_argument("--json", action="store_true", help="salida en JSON")
    r.add_argument("--uf-hoy", action="store_true", help="consulta el valor de la UF en internet")
    r.set_defaults(funcion=_revisar)

    t = sub.add_parser("rut", help="valida y formatea uno o más RUT")
    t.add_argument("ruts", nargs="+", metavar="RUT")
    t.add_argument("--sin-puntos", action="store_true")
    t.set_defaults(funcion=_rut)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.funcion(args)
    except DatosInvalidos as e:
        return _error(str(e))
    except OSError as e:
        return _error(f"{e.__class__.__name__}: {e}")
