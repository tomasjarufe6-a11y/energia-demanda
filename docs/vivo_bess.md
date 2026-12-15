# Vivo del Proyecto C (baterías)

Código: `src/energia/bess/live.py`. Workflows: `.github/workflows/bess-plan.yml` y
`.github/workflows/bess-settle.yml`. Plan: `PLAN.md`, C.7 y C.10.

**Estado: apagado.** Los workflows existen, pero no corren mientras falten la llave, el secret
y la variable del final.

## Qué hace cada workflow

### `bess-plan`: sello diario

D es mañana, en hora de Chile. La compuerta de D es a las 08:00 locales de D−1
(`contracts.gate`). A esa hora se conoce el CMg hasta el final de D−2 y nada de D−1.

1. Comprueba que existan `DATA_REPO_KEY`, `COORDINADOR_KEY` y `DATA_REPO`. Si falta alguno,
   falla con un `::error::` que lo nombra.
2. Clona el repo privado `vars.DATA_REPO` (`tomasjarufe6-a11y/energia-datos`) con la llave de
   despliegue, en `../energia-datos`. El almacén queda en `../energia-datos/bess`
   (`BESS_STORE_DIR`).
3. Corre `python -m energia.bess.live plan`:
   - si `predictions/bess/D.json` ya existe, no hace nada. Así el cron de respaldo nunca vuelve a sellar;
   - completa el almacén con el CMg **en línea** horario de las 8 barras, desde D−2 hacia atrás,
     hasta 35 días (`costo-marginal-online/v4`). No depende de que `bess-settle` haya corrido. Si
     el almacén ya está al día, no gasta llamadas. Corta el relleno 15 min antes de la compuerta;
   - pronostica y resuelve con las estrategias congeladas del vivo: **S3 (k = 4), S2 y S1b**, en
     las 8 barras, con la batería `REFERENCE` (9 MW / 36 MWh, 85 %, κ = 10 USD/MWh) y un
     horizonte de 48 h del que se ejecutan 24. El SoC inicial es el SoC final de lo ejecutado
     ayer;
   - escribe `predictions/bess/D.json` con:
     - el plan horario (carga y descarga en MW, SoC);
     - los precios pronosticados de S3, que son un derivado propio. S2 copia el CMg de D−2, un
       dato de terceros, así que sus precios no se publican;
     - los bloques y la ventana de S1b;
     - `emitido_el` (UTC), `compuerta`, `antes_de_compuerta` y `tardio`;
     - `code_fingerprint` más el SHA-256 de `live.py`.
4. Hace **commit del sello en su propio commit**, que solo contiene ese archivo, y lo sube con
   hasta 5 reintentos (`pull --rebase` entre intentos). Después comprueba que el commit esté en
   `origin` (`merge-base --is-ancestor`) y que el archivo esté en el árbol remoto.
5. Hace commit y push del almacén al repo privado, con la misma comprobación. Este paso corre
   aunque el plan falle, para no perder lo que ya bajó.

Un plan emitido después de la compuerta se publica igual, pero con `tardio: true`, y no cuenta
como sello. El Platino exige que ≥ 97 % de los días queden sellados a tiempo.

### `bess-settle`: liquidación diaria

Para cada `predictions/bess/D.json` con D ya terminado:

1. Llama a `split.check_scored_day(D)`. Solo pasan los días del tramo `live` (desde
   `LIVE_START` = 2026-12-16). Los demás se saltan y se informan como `bloqueado`.
2. Hace la liquidación **provisoria** con el CMg en línea de D. Si no estaba en el almacén, baja
   el día (9 llamadas). Desde D+15, intenta la **definitiva** con el CMg real
   (`costo-marginal-real/v4`, que el CEN publica hacia D+18): primero una sonda de 1 llamada y,
   si el día está completo, la descarga (9 llamadas). Hace como máximo 2 días reales por
   corrida. Cuando un día ya tiene liquidación definitiva, no se vuelve a tocar.
3. Escribe `predictions/bess/settled/D.json`. Por barra incluye `techo_usd` (LP de 24 h con
   los precios de liquidación, s0 = s_min y la energía final valorada en 0) y, por estrategia,
   `margen_usd`, `margen_plan_propio_usd`, `liquidado_con` y `captura`. Si el plan fue tardío,
   todas las estrategias se liquidan con el plan de S3 (C.10). No guarda precios crudos.
4. Sube el almacén al privado y la liquidación al público, y comprueba ambos push.

Los dos workflows comparten `concurrency: bess-live` (sin cancelar), así que nunca escriben a
la vez.

## Horarios

| Workflow | Cron (UTC) | Verano (UTC−3) | Invierno (UTC−4) |
|---|---|---|---|
| `bess-plan` | `7 9 * * *` | 06:07 | 05:07 |
| `bess-plan` (respaldo) | `37 10 * * *` | 07:37 | 06:37 |
| `bess-settle` | `17 14 * * *` | 11:17 | 10:17 |

Los dos cron de `bess-plan` caen antes de la compuerta de las 08:00 todo el año. Están fuera de
la hora en punto, porque GitHub atrasa los de `:00`. El primero deja casi 2 h de margen aunque
GitHub se atrase.

## Llamadas a la API por día en operación

Cada día de CMg cuesta 9 llamadas (`limit` 18.000; cada reintento por 403 cuenta como otra).

| Paso | Llamadas por día |
|---|---|
| `bess-settle`: en línea de ayer (provisoria) | 9 |
| `bess-settle`: real de ~D−15 a D−18 (sonda + día) | 1 + 9, más 1 por cada sonda que aún no encuentra el día |
| `bess-plan`: en línea de D−2 | 0 si `bess-settle` ya lo bajó; si no, 9 |
| **Total habitual** | **≈ 19–20** sin errores; hasta ≈ 40 con los 403/404 al azar |

Medido en el ensayo del 2026-12-15, con otros dos procesos usando la misma clave: 40 llamadas
alcanzaron para 2 días nuevos, unas 20 por día con los reintentos.

En el primer arranque, con el almacén vacío, `bess-plan` baja 35 días (≈ 315 llamadas, unos
25–40 min). Por eso conviene llenarlo antes en local (ver abajo).

## Almacén

`$BESS_STORE_DIR` (en local, por defecto `data/store/bess`, ignorado por `data/store/.gitignore`;
en Actions, `../energia-datos/bess`):

- `cmg_online_hourly/AAAA-MM.parquet`
- `cmg_real_hourly/AAAA-MM.parquet`

El formato es `cmg.HOURLY_COLS`, con el mes de la hora local. Las páginas crudas van a
`$BESS_RAW_DIR`, que en Actions queda fuera del repo y se descarta.

S1b recalibra sus bloques el día 1 de cada mes con los 365 días anteriores, hasta el día 1
menos 2. El relleno automático solo cubre 35 días, así que, sin historia importada, S1b usa
los días que haya en esa ventana y registra cuántos usó en `dias_ventana`. Si no hay ninguno,
ese día no planifica y lo anota en `errores`. Pasó en el ensayo, con solo 12–14 de diciembre
en el almacén. Para darle el año completo hay que importar un parquet horario
(`cmg.HOURLY_COLS`). Hoy `data/interim/bess/cmg_hourly.parquet` solo tiene el 2026-12-14; la
importación sirve recién cuando existan las exportaciones web o el relleno real:

```
uv run python -m energia.bess.live seed --from data/interim/bess/cmg_hourly.parquet --kind real
```

## Ensayo en local

```
uv run python -m energia.bess.live plan --dry-run --now now --max-calls 40
uv run python -m energia.bess.live plan --dry-run --now 2026-12-17T06:07:00-03:00
uv run python -m energia.bess.live settle --dry-run --max-calls 20
```

`--now` solo se acepta con `--dry-run`, porque un sello real lleva la hora real.

## Qué debe hacer Tomás para encenderlo

No están ejecutados. Requieren la cuenta `tomasjarufe6-a11y` (`gh auth switch` o
`GH_TOKEN` con su token).

1. Crear el repo privado de datos con un commit inicial, si todavía no existe:

   ```
   gh repo create tomasjarufe6-a11y/energia-datos --private --add-readme --description "Datos privados del vivo de energia-demanda (CMg de terceros)"
   ```

2. Crear una llave de despliegue **con escritura** en `energia-datos`, sin frase de paso:

   ```
   ssh-keygen -t ed25519 -N "" -C "energia-demanda bess" -f energia_datos_deploy
   gh repo deploy-key add energia_datos_deploy.pub --repo tomasjarufe6-a11y/energia-datos --allow-write --title "energia-demanda actions"
   ```

3. Guardar la llave privada como secret y el repo como variable en `energia-demanda`:

   ```
   gh secret set DATA_REPO_KEY --repo tomasjarufe6-a11y/energia-demanda < energia_datos_deploy
   gh variable set DATA_REPO --repo tomasjarufe6-a11y/energia-demanda --body "tomasjarufe6-a11y/energia-datos"
   ```

   Después, borrar los dos archivos de la llave del disco.

4. Comprobar que exista el secret de la API del Coordinador. Si no existe, crearlo; `gh` pide
   el valor por la terminal:

   ```
   gh secret list --repo tomasjarufe6-a11y/energia-demanda
   gh secret set COORDINADOR_KEY --repo tomasjarufe6-a11y/energia-demanda
   ```

5. (Recomendado) Llenar el almacén en local y subirlo al privado antes del primer cron, para no
   gastar 315 llamadas en la primera corrida:

   ```
   uv run python -m energia.bess.live plan --dry-run --now now --max-calls 400
   gh repo clone tomasjarufe6-a11y/energia-datos ../energia-datos
   cp -r data/store/bess ../energia-datos/bess
   git -C ../energia-datos add bess && git -C ../energia-datos commit -m "bess: almacén inicial" && git -C ../energia-datos push
   ```

6. Hacer commit y push de `live.py`, los workflows, los tests y este documento a `main`. Los
   cron de GitHub solo corren desde la rama por defecto. Después, para la primera prueba:

   ```
   gh workflow run bess-plan.yml --repo tomasjarufe6-a11y/energia-demanda
   gh run watch --repo tomasjarufe6-a11y/energia-demanda
   ```

   Si se dispara después de las 08:00, el plan queda tardío. Para que el primer sello cuente,
   hay que dispararlo antes de esa hora o esperar el cron de las 06:07.

7. Ajustar `split.LIVE_START` al día del primer sello real. Hoy es 2026-12-16, y
   `bess-settle` solo liquida días desde esa fecha.

## Encendido

Los dos workflows corren solo si la variable de repositorio `BESS_LIVE_ENABLED` vale `true` (`gh variable set BESS_LIVE_ENABLED --body true -R tomasjarufe6-a11y/energia-demanda`), después de configurar la llave del repo privado.
