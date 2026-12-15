# c7-proxy: proxy de la interfaz en lenguaje natural (C7)

Cloudflare Worker que recibe una pregunta del sitio, llama una sola vez a Claude Haiku 5.5 con una sola
herramienta, `simular` (tool use con `strict: true`), y devuelve los parámetros interpretados y un texto con
marcadores (`{{margen_anual}}`, `{{captura}}`…). El optimizador corre en el navegador y el navegador rellena los
marcadores: el modelo no produce ninguna cifra que llegue a la página (si su texto trae dígitos, se descarta y
se usa la plantilla). Patrón OptiGuide; diseño en `docs/investigacion/bess/08-presentacion-y-chat.md` y PLAN C.9.

**Estado: no desplegado.** Sin `PUBLIC_C7_PROXY_URL`, el sitio usa el traductor por reglas
(`web/src/lib/rule-translator.ts`).

## Piezas

- `src/logic.ts`: lógica pura (CORS, validación del cuerpo, solicitud a la API, interpretación de la respuesta,
  costo, rate limit en memoria). La prueban los tests de `web/` (`npm test`).
- `src/index.ts`: el Worker (SDK `@anthropic-ai/sdk` + runtime de Cloudflare).
- El esquema del escenario es el mismo del sitio: `web/src/lib/scenario.ts` (lo importa directo; wrangler lo empaqueta).

## Límites

| Límite | Valor | Dónde |
|---|---|---|
| Pregunta | ≤ 300 caracteres; cuerpo ≤ 8 KB | `logic.ts` |
| `max_tokens` | 400, `effort: low` | `logic.ts` |
| Modelo, sistema y herramienta | fijos en el servidor; el cliente solo manda texto (y el catálogo, validado) | `logic.ts` |
| Rate limit por IP | 5 cada 60 s (binding `[[ratelimits]]` de Cloudflare; si no existe, contador en memoria por instancia) | `wrangler.toml` |
| Tope diario | 500 consultas por instancia (`DAILY_CAP`) | `wrangler.toml` |
| CORS | solo `https://tomasjarufe6-a11y.github.io` (`ALLOWED_ORIGINS`) | `wrangler.toml` |
| Clave | solo como secret del Worker, `ANTHROPIC_API_KEY` | `wrangler secret put` |
| **Tope duro de dinero** | créditos prepagados en un workspace exclusivo, sin recarga automática | Consola de Claude |

El rate limit de Cloudflare es aproximado y se cuenta por ubicación; el contador en memoria y el tope diario son
por instancia. El único tope que no se puede saltar es el saldo prepagado.

## Modelo y costo

Verificado el 2026-12-15 en https://platform.claude.com/docs/en/about-claude/pricing:

- Modelo: **Claude Haiku 5.5**, ID `claude-haiku-5-5`.
- Precio (prompts de hasta 100.000 tokens): **US$0,10 por millón de tokens de entrada y US$0,50 por millón de salida**
  (lectura de caché US$0,01). Sobre 100.000 tokens sube a US$0,50 / US$2,50; aquí no aplica.
- Tool use agrega 286 tokens de prompt de sistema con `tool_choice: auto`.

**Costo estimado por consulta** (estimación; `npm run eval:llm` mide el real):

| | Tokens | US$ |
|---|---|---|
| Entrada: sistema (~1.300 caracteres) + herramienta con 11 barras y 5 períodos (~2.800) + 286 + pregunta | ≈ 1.700 | 0,00017 |
| Salida: texto con marcadores + llamada a `simular` (+ algo de razonamiento con `effort: low`) | ≈ 150–400 | 0,00008–0,00020 |
| **Total** | | **≈ US$0,0003 por consulta (≈ US$0,30 cada 1.000)** |

Peor caso con `max_tokens` = 400: ≈ US$0,00037. Correr las 80 evals cuesta ≈ US$0,03. Con US$5 de créditos
alcanzan unas 13.000 consultas.

## Lo que tiene que hacer Tomás (yo no creo cuentas ni claves)

1. **Cuenta de Cloudflare** (plan gratis): https://dash.cloudflare.com/sign-up.
2. **Consola de Claude**: https://platform.claude.com. Crear un **workspace exclusivo** para el sitio, cargar
   **US$5** de créditos (mínimo) **sin recarga automática**, y crear una **clave de API** en ese workspace.
   No pegar la clave en el chat ni en el repositorio.
3. Desplegar:

   ```bash
   cd workers/c7-proxy
   npm ci
   npx wrangler login                        # abre el navegador; entra con la cuenta de Cloudflare
   npx wrangler secret put ANTHROPIC_API_KEY # pega la clave cuando la pida (queda solo en Cloudflare)
   npx wrangler deploy                       # imprime la URL: https://c7-proxy.<cuenta>.workers.dev
   ```

   Probar sin el sitio (debe responder 200 con `kind` y `scenario`):

   ```bash
   curl -s https://c7-proxy.<cuenta>.workers.dev \
     -H 'Origin: https://tomasjarufe6-a11y.github.io' -H 'Content-Type: application/json' \
     -d '{"question":"batería de 5 MW y 2 horas en el norte"}'
   ```

4. **Medir y publicar las evals del LLM** (gasta ≈ US$0,03; tarda ~17 min por el rate limit de 5 por minuto):

   ```bash
   cd web
   C7_PROXY_URL=https://c7-proxy.<cuenta>.workers.dev npm run eval:llm   # escribe src/lib/evals/results-llm.json
   ```

5. **Encenderlo en el sitio**: en GitHub, Settings → Secrets and variables → Actions → Variables, crear
   `PUBLIC_C7_PROXY_URL` con la URL del Worker, y pasarla al paso de build del sitio (hoy no hay workflow de Pages en `.github/workflows/`; cuando exista,
   con `env: PUBLIC_C7_PROXY_URL: ${{ vars.PUBLIC_C7_PROXY_URL }}`). Localmente: `PUBLIC_C7_PROXY_URL=… npm run build`.

Para apagarlo: borrar la variable (el sitio vuelve a las reglas) o `npx wrangler delete`.

## Desarrollo

```bash
npm ci
npm run check                        # tsc
npx wrangler deploy --dry-run        # empaqueta sin desplegar
npx wrangler dev                     # local; necesita ANTHROPIC_API_KEY en .dev.vars (no versionar)
```
