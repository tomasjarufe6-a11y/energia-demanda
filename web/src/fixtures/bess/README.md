# Contratos de los JSON de `/baterias/`

La página `/baterias/` lee `web/public/data/bess/`. Los tipos viven en
`src/lib/bess-contracts.ts` (fuente de verdad: si este README y el archivo difieren, manda el `.ts`).
El exportador del proyecto (`src/energia/bess/export/`, **pendiente**) debe escribir exactamente esto.
Mientras no exista, `generate.mjs` escribe datos **sintéticos**:

```bash
npm run fixtures   # node src/fixtures/bess/generate.mjs --to-public  (~2 min)
```

## Reglas comunes

- Cada archivo trae `meta`: `schema_version: 1`, `synthetic`, `audited`, `generated_at` (ISO con zona), `source_commit`.
- `synthetic: true` → la página muestra la franja **"DATOS SINTÉTICOS — de prueba"** (los archivos que se leen
  al construir la activan en el HTML; los que se cargan en el navegador, al llegar).
- `audited: false` o `synthetic: true` → el titular, las respuestas, el % del techo mediano del registro y los
  costos de "equivocarse" se muestran como **hueco explícito** ("pendiente de auditoría"). Solo `audited: true`
  y `synthetic: false` publican cifras.
- Unidades: USD, MW, MWh, CMg en USD/MWh. Fracciones en 0–1. Horas 0–23 (inicio de intervalo, hora de Chile).
  Fechas `AAAA-MM-DD`. Nada viene formateado: la web formatea con `src/lib/format.ts`.
- `null` = todavía no existe (nunca un cero de relleno).

## Archivos

| Archivo | Tipo | Se lee | Sección |
|---|---|---|---|
| `index.json` | `BessIndex` | al construir | 1 (titular) y 3 (barras, períodos, valores por defecto) |
| `days.json` | `BessDays` | navegador | 2, un día en la vida |
| `grid/{bus}_{period}.json` | `BessGrid` | navegador | 3, respuesta instantánea |
| `prices/{bus}_{period}.json` | `BessPrices` | navegador (Worker) | 3, valor exacto |
| `cumulative.json` | `BessCumulative` | al construir | 4, cuánto habría ganado |
| `questions.json` | `BessQuestions` | al construir | 5, preguntas |
| `registry.json` | `BessRegistry` | al construir | 6, registro en vivo |

### `index.json`
`buses[{id,name}]`, `periods[{id,label,start,end}]`, `default_bus`, `default_period`,
`defaults{power_mw,duration_h,rte,wear_usd_mwh,capex_usd_kwh,om_frac_year,life_years}` y
`headline` (`null` hasta la auditoría) con `capture_rate`, `capture_ci`, `rule_capture_rate`,
`margin_usd_mw_year`, `margin_usd_total`, `bus`, `start`, `end`, `battery`, `status: provisional|final`.

### `days.json`
`battery`, `strategy` (p. ej. `"S4"`), `jumps{typical,cloudy,best,worst: {date, why}}` y `days[]` con arreglos de
24 valores: `price` (real), `forecast` (con el que se decidió, o `null`), `charge` y `discharge` (MW ≥ 0),
`soc` (0–1, al final de cada hora); y la cuenta del día: `bought_usd`, `sold_usd`, `wear_usd`,
`margin_usd = sold − bought − wear`, `ceiling_usd`.

### `grid/{bus}_{period}.json`
Por MW (P = 1), anualizado a 365 días. `axes{duration_h[8], rte[6], wear_usd_mwh[6]}` y tres arreglos planos
`margin`, `ceiling`, `cycles` de largo 8·6·6 = 288, con índice `(iDur·nRte + iRte)·nWear + iWear`.
`soc_convention: "start-empty-end-free"` (cada día empieza vacía y el final queda libre): **la misma** que usa
el Worker (`src/lib/bess-lp.ts`). La grilla debe calcularse con el mismo LP para que el "≈" y el exacto coincidan.

### `prices/{bus}_{period}.json`
`start` y `real` (horario, múltiplo de 24), `forecast` (mismo largo, pronóstico a la compuerta) o `null`.
Con `forecast: null` el simulador solo puede dar el techo.

### `cumulative.json`
`dates[]` y tres acumulados diarios en USD/MW: `ceiling`, `strategy`, `rule`; `costly_days[{date, cost_usd_mw, note}]`
(los 5 días en que más costó equivocarse).

### `questions.json`
`questions[{id, question, answer|null, chart{type,unit,categories,series[{name,values}]}|null, params|null, predict{prompt,options}|null}]`.
`params` abre el simulador con esos valores.

### `registry.json`
`live_since|null` y `entries[{date, planned_at, commit, commit_url, charge_hours[], discharge_hours[], status: pending|provisional|final, margin_usd, ceiling_usd}]`.

## Lo sintético

Dos barras ("Barra sintética norte/centro") y dos años ("Año sintético 1/2") con precios inventados en forma de pato
solar, días nublados al azar y un pronóstico con error. Los registros no tienen sello (`commit: null`). Nada de esto
se parece a propósito a un resultado: sirve solo para construir y probar la página.
