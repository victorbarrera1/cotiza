"""Genera docs/demo.gif ejecutando comandos reales de cotiza y mostrando el PDF resultante.

Uso:  uv run --with pillow --with pypdfium2 python scripts/demo_gif.py

Cada comando se ejecuta de verdad (dentro de una carpeta temporal con los ejemplos)
y su salida se dibuja en una terminal animada. Al final se muestra el PDF generado.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
DEMO = [
    "cotiza nueva cotizacion.yaml",
    "cotiza rut 12.345.678-4",
    "cotiza revisar ejemplos/cotizacion.yaml",
    "cotiza pdf ejemplos/cotizacion.yaml",
]
PDF_FINAL = "ejemplos/cotizacion.pdf"

ANCHO, ALTO = 980, 560
MARGEN, LINEA, TAM = 22, 24, 17
FONDO, TEXTO, PROMPT, GRIS = (24, 26, 33), (230, 232, 238), (126, 211, 133), (150, 156, 170)
ROJO = (240, 113, 120)
FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consola.ttf",
]


def fuente(tam: int = TAM) -> ImageFont.FreeTypeFont:
    for ruta in FUENTES:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tam)
    return ImageFont.load_default()


def ejecutar(comando: str, carpeta: Path) -> list[str]:
    args = shlex.split(comando)
    if args[0] == "cotiza":
        args = [sys.executable, "-m", "cotiza", *args[1:]]
    r = subprocess.run(args, capture_output=True, text=True, cwd=carpeta, env=dict(os.environ))
    return (r.stdout + r.stderr).rstrip("\n").splitlines()


def color(linea: str):
    return ROJO if linea.startswith("cotiza:") else TEXTO


def ventana(titulo: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (ANCHO, ALTO), FONDO)
    d = ImageDraw.Draw(img)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse((MARGEN + i * 22, 12, MARGEN + i * 22 + 12, 24), fill=c)
    if titulo:
        f = fuente(14)
        d.text(((ANCHO - f.getlength(titulo)) / 2, 10), titulo, font=f, fill=GRIS)
    return img, d


def cuadro(lineas: list[tuple[str, tuple]], fnt, cursor: bool) -> Image.Image:
    img, d = ventana("terminal")
    visibles = lineas[-((ALTO - 50) // LINEA) :]
    y = 44
    for texto, col in visibles:
        if texto.startswith("$ "):
            d.text((MARGEN, y), "$", font=fnt, fill=PROMPT)
            d.text((MARGEN + 20, y), texto[2:], font=fnt, fill=TEXTO)
        else:
            d.text((MARGEN, y), texto, font=fnt, fill=col)
        y += LINEA
    if cursor and visibles:
        ultimo = visibles[-1][0]
        x = MARGEN + (fnt.getlength(ultimo[2:]) + 20 if ultimo.startswith("$ ") else 0)
        d.rectangle((x + 2, y - LINEA + 3, x + 11, y - 3), fill=GRIS)
    return img


def cuadros_pdf(ruta: Path) -> list[tuple[Image.Image, int]]:
    """Muestra la primera página del PDF y la recorre hacia abajo."""
    pagina = pdfium.PdfDocument(str(ruta))[0]
    ancho_pagina = 720
    escala = ancho_pagina / pagina.get_width()
    imagen = pagina.render(scale=escala).to_pil().convert("RGB")
    alto_visible = ALTO - 50
    recorrido = max(0, int(imagen.height * 0.64) - alto_visible)
    resultado = []
    pasos = [0] * 1 + [round(recorrido * i / 8) for i in range(1, 9)]
    for n, desde in enumerate(pasos):
        img, _ = ventana(ruta.name)
        recorte = imagen.crop((0, desde, ancho_pagina, desde + alto_visible))
        img.paste(recorte, ((ANCHO - ancho_pagina) // 2, 40))
        espera = 2600 if n == 0 else (3800 if n == len(pasos) - 1 else 90)
        resultado.append((img, espera))
    return resultado


def main(comandos: list[str]) -> None:
    fnt = fuente()
    cuadros: list[Image.Image] = []
    tiempos: list[int] = []
    pantalla: list[tuple[str, tuple]] = []

    def agregar(cursor: bool, ms: int):
        cuadros.append(cuadro(pantalla, fnt, cursor))
        tiempos.append(ms)

    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        shutil.copytree(RAIZ / "ejemplos", carpeta / "ejemplos")
        for comando in comandos:
            salida = ejecutar(comando, carpeta)
            pantalla.append(("$ ", TEXTO))
            agregar(True, 500)
            for i in range(2, len(comando) + 1, 2):
                pantalla[-1] = ("$ " + comando[:i], TEXTO)
                agregar(True, 45)
            pantalla[-1] = ("$ " + comando, TEXTO)
            agregar(True, 350)
            pantalla.extend((s, color(s)) for s in salida)
            pantalla.append(("", TEXTO))
            agregar(False, 1900)
        for img, ms in cuadros_pdf(carpeta / PDF_FINAL):
            cuadros.append(img)
            tiempos.append(ms)

    destino = RAIZ / "docs" / "demo.gif"
    destino.parent.mkdir(exist_ok=True)
    paleta = [c.quantize(colors=64, method=Image.Quantize.MEDIANCUT) for c in cuadros]
    paleta[0].save(
        destino, save_all=True, append_images=paleta[1:], duration=tiempos, loop=0, optimize=True
    )
    print(f"{destino} ({destino.stat().st_size // 1024} KB, {len(cuadros)} cuadros)")


if __name__ == "__main__":
    main(sys.argv[1:] or DEMO)
