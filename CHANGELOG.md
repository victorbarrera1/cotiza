# Cambios

Todos los cambios importantes del proyecto se anotan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y las versiones siguen [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [0.1.0] - 2026-12-15

### Agregado

- Cotizaciones, presupuestos y notas de cobro en PDF A4 desde YAML o JSON.
- Validación y formato del RUT, con el dígito verificador correcto cuando no cuadra.
- Cálculo chileno de totales: IVA 19 % sobre el neto afecto, ítems exentos, descuento por ítem y global, redondeo comercial.
- Montos en pesos o UF, con el equivalente en pesos y la opción de consultar la UF del día (`--uf-hoy`, `valor_uf: auto`).
- Total en palabras con apócope correcta («veintiún mil», «un millón de pesos»).
- Lectura de montos con punto de miles y coma decimal (`28.000`, `18,5`).
- Errores de datos agrupados por campo (`items[2].precio: no es un número`).
- CLI con los comandos `nueva`, `revisar` (texto o JSON), `pdf` y `rut`.
- Color y logo configurables.
- Ejemplos, GIF de demostración, pruebas y CI en Linux, Windows y macOS.

[Sin publicar]: https://github.com/victorbarrera1/cotiza/compare/v0.1.0...develop
[0.1.0]: https://github.com/victorbarrera1/cotiza/releases/tag/v0.1.0
