# cotiza 🇨🇱

**Cotizaciones chilenas en PDF desde un archivo de texto, al tiro.**
Escribes los ítems en YAML o JSON y `cotiza` arma un PDF listo para enviar: RUT validado, IVA 19 %, ítems exentos, descuentos, montos en pesos o en UF con su equivalente en pesos, y el total en palabras. Sirve igual para cotizaciones, presupuestos y notas de cobro.

[![pruebas](https://github.com/victorbarrera1/cotiza/actions/workflows/pruebas.yml/badge.svg)](https://github.com/victorbarrera1/cotiza/actions/workflows/pruebas.yml)
[![licencia MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

![demo de cotiza en la terminal y el PDF que genera](docs/demo.gif)

```bash
uvx --from git+https://github.com/victorbarrera1/cotiza cotiza nueva
```

Eso crea `cotizacion.yaml` con un ejemplo para editar. Luego `cotiza pdf cotizacion.yaml` y listo. Solo necesitas [uv](https://docs.astral.sh/uv/).

Mira los PDF de ejemplo: [cotización en pesos](docs/ejemplo-cotizacion.pdf) · [presupuesto en UF](docs/ejemplo-uf.pdf).

> *English summary below.*

## ¿Por qué?

Las pymes y los freelancers en Chile cotizan todo el día, y casi siempre en una planilla copiada de la anterior: el IVA mal redondeado, el RUT del cliente con el dígito verificador equivocado, la UF de hace tres meses. Los generadores web piden cuenta y guardan tus datos.

- **Tus datos son un archivo de texto**: lo versionas con git, lo copias para el próximo cliente o lo genera tu propio sistema (o tu agente de IA).
- **Reglas chilenas de verdad**: IVA sobre el neto afecto, ítems exentos aparte, redondeo comercial a pesos, montos con punto de miles y coma decimal.
- **Detecta errores antes de enviar**: te dice exactamente qué campo está mal, por ejemplo `cliente.rut: debería ser 5 (12.345.678-5)`.
- **Funciona sin internet**. Solo la opción `--uf-hoy` consulta el valor de la UF.
- **Librería y CLI**: úsalo desde la terminal o desde tu código Python.

## Instalación

```bash
# Usarlo sin instalar
uvx --from git+https://github.com/victorbarrera1/cotiza cotiza --help

# Instalarlo como comando
uv tool install git+https://github.com/victorbarrera1/cotiza
# o con pipx
pipx install git+https://github.com/victorbarrera1/cotiza
```

## Uso

```bash
cotiza nueva                              # crea cotizacion.yaml para editar
cotiza nueva cobro.yaml --tipo nota_cobro # nota de cobro con fecha de vencimiento
cotiza nueva arriendo.yaml --moneda uf    # montos en UF
cotiza revisar cotizacion.yaml            # valida y muestra los totales
cotiza revisar cotizacion.yaml --json     # lo mismo en JSON, para otros programas
cotiza pdf cotizacion.yaml                # genera cotizacion.pdf
cotiza pdf cotizacion.yaml -o envios/2026-042.pdf
cotiza pdf arriendo.yaml --uf-hoy         # consulta la UF del día
cotiza rut 12.345.678-4                   # valida un RUT y te dice el DV correcto
```

## El archivo

```yaml
tipo: cotizacion          # cotizacion, presupuesto o nota_cobro
numero: "2026-042"
fecha: 2026-12-15
moneda: CLP               # CLP o UF
validez_dias: 15

emisor:
  nombre: Estudio Web SpA
  rut: 11.111.111-1
  giro: Desarrollo de software
  direccion: Av. Ejército 441
  comuna: Santiago
  email: contacto@ejemplo.cl

cliente:
  nombre: Farmacia Los Aromos Ltda.
  rut: 22.222.222-2
  contacto: María José Rojas

items:
  - descripcion: Sitio web con catálogo de productos
    cantidad: 1
    unidad: proyecto
    precio: 1.200.000
  - descripcion: Integración con el sistema de inventario
    cantidad: 16
    unidad: horas
    precio: 28.000
    descuento_pct: 10
  - descripcion: Dominio .cl por un año
    precio: 10.950
    exento: true

condiciones:
  - "Forma de pago: 50% al aceptar y 50% contra entrega."

notas: Incluye 3 meses de soporte.

estilo:
  color: "#1F4E79"
  logo: logo.png          # opcional, ruta relativa al archivo
```

| Campo | Qué es | Por defecto |
|---|---|---|
| `tipo` | `cotizacion`, `presupuesto` o `nota_cobro` | `cotizacion` |
| `numero` | Número o código del documento | obligatorio |
| `fecha` | `AAAA-MM-DD` | hoy |
| `moneda` | `CLP` o `UF` | `CLP` |
| `validez_dias` | Días de validez de la oferta | 15 (ninguno en notas de cobro) |
| `vencimiento` | Fecha límite de pago | — |
| `iva_pct` | Tasa de IVA | 19 |
| `descuento_pct` | Descuento global, se aplica al neto y al exento | 0 |
| `valor_uf` | Valor de la UF para mostrar el total en pesos, o `auto` | — |
| `fecha_uf` | Día de ese valor de UF | — |
| `emisor`, `cliente` | `nombre` (obligatorio), `rut`, `giro`, `direccion`, `comuna`, `ciudad`, `email`, `telefono`, `contacto`, `web` | — |
| `items[]` | `descripcion`, `precio` (obligatorios), `cantidad`, `unidad`, `descuento_pct`, `exento`, `codigo` | cantidad 1 |
| `condiciones` | Lista de textos o un texto con una condición por línea | — |
| `notas` | Texto libre | — |
| `estilo` | `color` en hexadecimal y `logo` PNG o JPG | azul `#1F4E79` |

**Montos**: escribe como en Chile, con punto de miles y coma decimal: `1.200.000`, `28.000`, `18,5`. También se acepta `1500.5`. Un número con un solo punto y tres decimales (`28.000`) se lee como miles.

### Cómo se calculan los totales

1. Subtotal de cada ítem = cantidad × precio − descuento del ítem (pesos al entero, UF a dos decimales; 0,5 sube).
2. Se separan los ítems afectos de los exentos y a cada grupo se le resta el `descuento_pct` global.
3. IVA = neto afecto × 19 %, redondeado.
4. Total = neto + exento + IVA. En UF, si hay `valor_uf`, se muestra el equivalente en pesos.

## Desde Python

```python
from cotiza.carga import cargar
from cotiza.pdf import guardar_pdf

cot = cargar("cotizacion.yaml")
print(cot.totales().total)          # 2025858 con ejemplos/cotizacion.yaml
guardar_pdf(cot, "cotizacion.pdf")
```

También puedes armar la cotización sin archivo con `cotiza.modelo.Cotizacion`, `Parte` e `Item`, o desde un `dict` con `cotiza.carga.desde_dict`.

## UF del día

Con la opción `--uf-hoy`, `cotiza` consulta la UF de la fecha de la cotización en [mindicador.cl](https://mindicador.cl). Si el archivo dice `valor_uf: auto`, como el que crea `cotiza nueva --moneda uf`, esa opción es obligatoria. Si tienes instalado [altiro](https://github.com/victorbarrera1/altiro), usa su cliente, que consulta primero la API oficial de la CMF.

## Lo que cotiza no hace

`cotiza` genera documentos **no tributarios**. No emite facturas ni boletas electrónicas y no envía nada al SII. Cada PDF lo dice en el pie de página. Para facturar usa el portal del SII o tu sistema de facturación electrónica.

## Contribuir

Las ideas y los pull requests son bienvenidos. Lee [CONTRIBUTING.md](CONTRIBUTING.md) para el flujo de ramas y el formato de commits, y el [CHANGELOG](CHANGELOG.md) para ver qué trae cada versión.

```bash
uv run --group dev pytest -q
uv run --with pillow --with pypdfium2 python scripts/demo_gif.py   # regenera el GIF
```

## English summary

**cotiza** turns a YAML or JSON file into a Chilean-style quote (*cotización*), estimate or payment request as a PDF. It validates RUT tax IDs, applies 19 % VAT (IVA) to taxable items only, supports tax-exempt lines and discounts, prices in Chilean pesos or UF (with the peso equivalent, optionally fetched for the quote's date), and prints the total in Spanish words. It works offline, as a CLI (`cotiza nueva`, `cotiza revisar`, `cotiza pdf`, `cotiza rut`) and as a Python library. It does **not** issue tax documents to the SII.

## Licencia

[MIT](LICENSE) © Víctor Barrera
