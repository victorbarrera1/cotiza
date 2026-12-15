# Cómo contribuir a cotiza

¡Gracias por darte el tiempo! Este proyecto es pequeño y se agradece cualquier ayuda: reportar un error, proponer un campo nuevo, mejorar el PDF o la documentación.

## Antes de empezar

- Revisa los [issues abiertos](https://github.com/victorbarrera1/cotiza/issues) por si alguien ya lo propuso.
- Para cambios grandes (un formato nuevo, otra plantilla de PDF, cambios en el cálculo de impuestos), abre primero un issue para conversarlo.

## Preparar el entorno

Necesitas [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/victorbarrera1/cotiza
cd cotiza
uv run --group dev pytest -q        # pruebas
uv run --group dev ruff check src tests scripts
uv run cotiza pdf ejemplos/cotizacion.yaml
```

## Flujo de ramas (gitflow)

- `main` tiene solo versiones publicadas, cada una con su tag (`v0.1.0`, …).
- `develop` es la rama de integración. Los pull requests van contra `develop`.
- Cada cambio vive en su propia rama creada desde `develop`:
  - `feature/<tema>` para funciones nuevas y correcciones.
  - `release/<versión>` para preparar una versión (CHANGELOG y número de versión). Se une a `main` con su tag y de vuelta a `develop`.
  - `hotfix/<tema>` para un error urgente en `main`.
- Las ramas se unen con `git merge --no-ff` para que el historial muestre cada tema.

## Commits

Commits pequeños, uno por tema, en español y con el formato
[Conventional Commits](https://www.conventionalcommits.org/es/):

```
tipo(ámbito): descripción en minúscula
```

Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `style`, `chore`. Ejemplos:

```
feat(pdf): mostrar el código de cada ítem
fix(carga): aceptar porcentajes con coma decimal
test(modelo): IVA con descuento global y exentos
```

Si el mensaje necesita la palabra «y» para describir dos cosas distintas, probablemente son dos commits.

## Pull requests

- Incluye pruebas para todo cambio en el cálculo o en la carga de datos.
- Si cambias el PDF, adjunta una captura del antes y el después.
- `pytest` y `ruff` deben pasar; la CI lo revisa en Linux, Windows y macOS.

## Alcance

cotiza genera documentos **no tributarios** (cotizaciones, presupuestos y notas de cobro). No emite facturas ni boletas electrónicas ni se conecta al SII para emitir: eso queda fuera del proyecto.
