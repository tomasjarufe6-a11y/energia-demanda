# BESS 08: cómo presentar el optimizador de baterías y cómo hacer el chat (C7)

Investigación del 15-dic-2026. Solo lectura y web. Cada afirmación lleva fuente y estado:
**verificado** = leí la página de la fuente primaria, o un extracto de ella que trae el buscador.
**no verificado** = viene de un tercero, de memoria, o la página no se dejó leer (403 o muro de pago).
Las estimaciones mías van marcadas como **estimación**.

No repito lo que ya está en `docs/investigacion/09-presentacion.md` (aria y decals de ECharts,
Okabe-Ito, contraste 3:1, tabla "ver datos", `prefers-reduced-motion` como regla general). Aquí solo
agrego lo propio de baterías, la animación de 24 h y el chat.

---

## 1. Cómo lo presentan los mejores

| Quién | Qué muestran y cómo | Qué copio | Estado / fuente |
|---|---|---|---|
| **Fraunhofer ISE, Energy-Charts: simulador de precios** (lanzado el 1-oct-2026) | El usuario elige 3 cosas: GW de baterías (0–20), duración (2–6 h) y escenario de mercado. Muestra por semana el precio real vs. el simulado, **la potencia de carga y descarga, el nivel de carga**, el solar, el eólico y la demanda. Resolución de 15 min, datos descargables, cinco idiomas. Supuestos explícitos: eficiencia del 86 %, costo de degradación incluido, la flota maximiza la ganancia semanal. Se declara un **"what-if", no un pronóstico** | Es el referente más cercano a mi sección 2+3: **precio + carga/descarga + nivel en paneles apilados** y pocos controles. Copio también la frase "qué pasaría si, no pronóstico" y el 86 % como valor de referencia para la eficiencia | verificado: https://www.ise.fraunhofer.de/en/press-media/press-releases/2026/energy-charts-data-platform-launches-price-simulator.html ; herramienta: https://energy-charts.info/charts/price_spot_market_simulated/chart.htm?l=en&c=DE (no la abrí, carga por JS) |
| Mismo simulador: resultado clave | Con 20 GW/2 h en Alemania 2025, el spread diario promedio (cuarto de hora más caro menos el más barato) **baja de 130 a 53 €/MWh** y las horas con precio negativo bajan de 575 a 271 | Es la mejor evidencia para mi sección 7: **mi batería es "tomadora de precios"**; si muchas hacen lo mismo, el spread se come a sí mismo | verificado: misma URL |
| **Modo Energy: TB spreads** | Define TB*n* = suma de los *n* precios horarios más altos del día menos los *n* más bajos, y lo presenta como **techo teórico** del arbitraje diario. Usa TB2 en ERCOT y TB4 en CAISO, según la duración típica de las baterías. Compara mercados con percentiles P10/P50/P90 | Usar **TB*n* con *n* = duración de mi batería** como regla simple o como techo rápido, con el mismo nombre para que un lector del rubro lo reconozca | verificado: https://modoenergy.com/research/top-bottom-tb-price-spreads-revenue-benchmark-us-iso-explainer (24-jul-2025); https://modoenergy.com/benchmarking/methodology/tbs |
| **Modo Energy: capture rate** | "Capture rate" = ingreso real / techo teórico (TB1 o TB2 en tiempo real). En ERCOT 2025 el promedio fue de ~38 % (enero) a ~85 % (mayo) | **Mi número del titular debería ser un capture rate**: "mi estrategia capturó X % del techo". Es la métrica del rubro y da una escala para comparar (38–85 %) | verificado: https://modoenergy.com/research/en/ercot-capture-rates-benchmarking-optimizer-performance-jupiter-power-hunt-energy-network-smt (21-ago-2025). Cómo lo grafican: no verificado (muro de pago) |
| **Modo Energy: índice ME BESS** | Ingresos en **£k/MW/año** por mes, separados por servicio (mayorista, Balancing Mechanism, respuesta de frecuencia, capacidad…). El índice usa ingresos realizados y la metodología se publica aparte | Unidad **US$/MW-año** (o US$/kW-año) para que el número sea comparable; metodología en página o sección propia | verificado (texto): https://modoenergy.com/research/en/gb-bess-revenues-october-2026-gas-prices-spreads-balancing-mechanism-mdo-mdb ; https://modoenergy.com/product/index-licensing . El gráfico apilado en sí: no verificado (muro de pago) |
| **Ember: "Batteries have unlocked the era of anytime solar"** (12-ago-2026) | Perfiles horarios de la participación solar a lo largo del día, comparando H1 2023 vs. H1 2026, y ventanas de tarde (19–21 h). Sección de metodología separada. Llama "techo teórico" al 34 % | Contexto chileno listo para la introducción: **Chile pasó de casi 0 a más del 10 % de la demanda de 19–21 h cubierta por baterías (H1 2026), sumó 4 GWh en 2025 (total 7,6 GWh)**. Copio rotular los techos como techos | verificado: https://ember-energy.org/latest-insights/batteries-have-unlocked-the-era-of-anytime-solar |
| **GridStatus** (blog RTC+B, 18-feb-2026) | Avanza de la flota a la unidad: primero los agregados, después casos de baterías individuales con **SOC, SOC mín./máx. y estado** superpuestos. Muchas comparaciones de antes y después. **Después de cada gráfico, una nota sobre rarezas de los datos** | El patrón "gráfico + advertencia" debajo de cada gráfico, y mostrar el SOC con sus límites como banda | verificado: https://blog.gridstatus.io/rtc-b-60-days-later-in-ercot/ |
| **ERCOT**, panel de almacenamiento | Promedios de 5 min de descarga, carga y neto; **la carga se dibuja negativa** | Convención de signo: descarga hacia arriba y carga hacia abajo, en barras divergentes | verificado por extracto: https://ercot.com/gridmktinfo/dashboards/energystorageresources |
| **NYT, "Giant Batteries Are Transforming the Way the U.S. Uses Electricity"** (Plumer y Popovich, 7-may-2024) | Perfiles de un día de California y Texas en los que se ve a las baterías reemplazando el gas en la tarde (pico de 7.046 MW el 30-abr-2024 entre 19 y 22 h) | El "un día concreto con fecha" es más fuerte que un promedio: mi sección 2 debe abrir en **un día real con fecha**, no en un día sintético | verificado por extracto: https://lps.pagedeck.com/brand/nytimes.com/interactive-2024-05-07-climate-battery-electricity-solar-california-texashtml ; detalles del gráfico no verificados |
| **Our World in Data** | Cada gráfico tiene selectores, descarga CSV y API, y una sección **"Sources and processing"** con cada fuente en un bloque `<details>` (descripción, fecha de descarga, URL, cita) más un "How we process data" | Mi sección 7: bloques `<details>` plegables, uno por supuesto, cada uno con fuente y fecha | verificado: https://ourworldindata.org/grapher/share-electricity-solar |
| **Tesla Autobidder, Aurora, Fluence** | Material comercial; no encontré una descripción pública de sus gráficos de despacho | Nada concreto | no verificado: https://www.tesla.com/support/energy/tesla-software/autobidder |
| **Electricity Maps** | Paneles de 24 h con etiquetas "Preliminary" y "Forecast" | Etiquetar el dato provisorio vs. definitivo (ya está en el plan) | verificado por extracto: https://electricitymaps.com/platform/map |

### Explicadores interactivos: principios que aplican

| Principio | Aplicación | Estado / fuente |
|---|---|---|
| Bret Victor, *reactive documents*: "The reader can play with the premise and assumptions of various claims, and see the consequences update immediately". El autor **muestra su modelo** para que lo revisen. *Explorable examples*: varias vistas enlazadas y el autor sigue guiando | Simulador (sección 3) **dentro del texto**: los números de la prosa cambian con las barras ("con 4 horas, ganaría **US$ X**/MW-año, un **Y %** del techo") | verificado: https://worrydream.com/ExplorableExplanations/ (2011) |
| Hohman, Conlen, Heer y Chau, *Distill* (11-sep-2020): animación para transiciones y narrativa; simulaciones en el navegador; **pedir una predicción antes de revelar** ("You Draw It"); dejar reproducir, pausar y adelantar; detalle a pedido. Advertencias: **solo una fracción de los lectores interactúa**, la accesibilidad es un problema abierto y no todo necesita interacción | (a) Todo número importante debe verse **sin tocar nada**. (b) En la sección 5, una pregunta de predicción: "¿a qué hora crees que carga?". (c) Reproducir/pausar/paso a paso en la sección 2 | verificado: https://distill.pub/2020/communicating-with-interactive-articles/ |
| The Pudding (Russell Samora, abr-2017): diseñar primero para móvil; no usar steppers ni swipe que reemplacen el scroll; alturas con `window.innerHeight`, no `vh`; `matchMedia` sincronizado con el CSS; separar la configuración del gráfico de su dibujo (en el resize se actualiza, no se reconstruye); **reemplazar el hover** por texto fijo; pocos pasos | Sin hover obligatorio: la lectura de la hora actual va en un texto fijo arriba del gráfico. Nada de *scrollytelling* largo: una animación con botón | verificado: https://pudding.cool/process/responsive-scrollytelling/ (antes se le atribuía a Goldenberg; el autor es Samora) |

---

## 2. Animación con ECharts

| Tema | Hallazgo | Recomendación | Estado / fuente |
|---|---|---|---|
| Sincronizar gráficos separados | `echarts.connect(group)` enlaza la interacción de varias instancias que tienen el mismo `chart.group`; `disconnect` las separa | Usarlo **solo** si los 3 paneles tienen que ser componentes separados | verificado: https://echarts.apache.org/en/llms-documents/api-parts/api.echarts.md |
| Una sola instancia con 3 grids | `axisPointer.link` enlaza los ejes de un mismo `link group` ("move together"), por índice, nombre, id o `'all'`. `triggerOn` admite `'mousemove'`, `'click'` y `'none'` | **Mejor opción: 1 instancia, 3 `grid` apilados, `xAxis` 0–23 compartido por posición y `axisPointer: {link: [{xAxisIndex: 'all'}]}`.** Un solo canvas (menos memoria en móvil), un tooltip y un resize. Con `triggerOn: 'none'`, el cursor lo mueve la animación vía `dispatchAction({type: 'showTip'})` | verificado: https://echarts.apache.org/en/llms-documents/option-parts/option.axisPointer.md ; `dispatchAction showTip` es de memoria, **no verificado** |
| Componente `timeline` | `autoPlay`, `playInterval` (2000 ms por defecto), `loop`, `rewind`, `controlStyle`. Cada tick fusiona su opción con la `baseOption`. Advierte que **demasiados canvas (`zlevel`) aumentan la memoria y pueden botar el navegador en el celular** | **No usarlo para las 24 h.** Sus controles se dibujan dentro del canvas y la documentación de aria no menciona teclado. Mejor controles HTML propios (`<button>` y `<input type=range>`) que llamen a `setOption`. Sirve, a lo más, para pasar entre días | verificado: https://echarts.apache.org/en/llms-documents/option-parts/option.timeline.md ; falta de teclado: verificado por ausencia en https://echarts.apache.org/handbook/en/best-practices/aria/ |
| `dataZoom` | Existen `inside` y `slider` | No sirve para 24 h. Usar `inside` (pellizco) solo en la curva acumulada anual (sección 4), con botones "último mes / año" en HTML | índice verificado: https://echarts.apache.org/en/llms.txt |
| Cómo animar sin que salte el eje | — | Dibujar el día completo **atenuado** desde el inicio y "pintar" la parte transcurrida encima: una segunda serie con datos hasta la hora *h*, o `markArea` hasta *h*, más una `markLine` vertical en *h*. Ejes fijos (`min`/`max` del día); ritmo de 400–600 ms por hora (24 h ≈ 12 s); `animationDurationUpdate` corto | **estimación** (patrón de diseño); opciones `markArea`/`markLine`: de memoria, no verificado |
| Renderizador en móvil | Canvas es el predeterminado y el mejor con muchos datos. El handbook dice que **SVG usa menos memoria y rinde mejor en móviles** en ciertos casos, sin borrosidad al hacer zoom | Sección 2 (72 puntos) y sección 3: `renderer: 'svg'`. Sección 4 (8.760 puntos por serie × 3): canvas + `sampling: 'lttb'`, o agregar a diario (365 puntos) | verificado: https://echarts.apache.org/handbook/en/best-practices/canvas-vs-svg/ ; `sampling: 'lttb'`: de memoria, no verificado |
| Modo oscuro | ECharts 6 trae `setTheme` dinámico; el ejemplo oficial escucha `matchMedia('(prefers-color-scheme: dark)')` y llama `chart.setTheme('dark' \| 'default')`. Volver a inicializar provoca "repeated animations" | Usar `setTheme` cuando cambie la clase `dark` del sitio (MutationObserver sobre `<html>`), no `dispose`+`init`. Registrar un tema propio con los tokens del sitio | verificado: https://echarts.apache.org/handbook/en/basics/release-note/v6-feature |
| Movimiento reducido | ECharts no lo detecta solo (no aparece en la documentación revisada) | Con `prefers-reduced-motion: reduce`: `animation: false`, **sin reproducción automática**, el día se muestra completo y el botón avanza de a 1 hora sin interpolar | regla general verificada en 09-presentacion.md; que ECharts no lo detecte: verificado por ausencia en la documentación revisada |
| Teclado y lector de pantalla | La documentación de aria no trae navegación por teclado | Barra deslizante de horas como `<input type=range>` nativo (las flechas mueven la hora). Bajo el gráfico, un `aria-live="polite"` que se actualice **solo al pausar o al mover la barra**, no en cada fotograma: "14:00 · precio 0 US$/MWh · cargando 48 MW · batería 62 %" | verificado (falta de teclado); patrón: estimación |

---

## 3. C7: chat en un sitio estático sin exponer claves

### 3.1 Opciones

| Opción | Cómo funciona | Pros | Contras | Estado / fuente |
|---|---|---|---|---|
| **A. Claude desde el navegador con la clave** | La API acepta CORS solo con el encabezado `anthropic-dangerous-direct-browser-access: true` | — | Anthropic: "Anyone who uses a webpage can read a credential in that page's code". **Descartada** | verificado: https://platform.claude.com/docs/en/manage-claude/authentication |
| **B. Proxy en Cloudflare Workers (recomendada)** | El Worker guarda la clave como secreto, fija el modelo, el prompt de sistema y las herramientas, y reenvía. Plan gratis: **100.000 solicitudes/día, 10 ms de CPU por invocación**. Binding de rate limit: `limit` por período de **10 o 60 s**, por clave; es aproximado y **cuenta por separado en cada ubicación de Cloudflare** (para un límite global estricto, usar Durable Objects) | Gratis, sin cambiar de hosting (el sitio sigue en GitHub Pages) | Que el rate limit esté en el plan gratis: **no verificado**. Que esperar al `fetch` no cuente como CPU: **no verificado** (de memoria) | verificado: https://developers.cloudflare.com/workers/platform/pricing/ ; https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/ |
| B': Turnstile delante | Token del widget validado en el servidor con `POST https://challenges.cloudflare.com/turnstile/v0/siteverify`. Cada token sirve una sola vez (`timeout-or-duplicate` si se reutiliza); rechazar si falta o si falla | Frena bots baratos | Que sea gratis: no verificado | verificado: https://developers.cloudflare.com/turnstile/get-started/server-side-validation/ |
| Detalle del proxy | Si el back end reenvía la solicitud del navegador tal cual, **conserva el `Origin`** y la API la trata como solicitud de navegador | El Worker debe **construir una solicitud nueva**, no reenviar la recibida | verificado: misma página de autenticación |
| C. Funciones de Vercel | Hobby: 300 s máx., 2 GB / 1 vCPU | Funciona igual | Obliga a otra plataforma; invocaciones gratis incluidas y uso "no comercial": **no verificado** | verificado (duración/memoria): https://vercel.com/docs/limits |
| D. LLM en el navegador (WebLLM / transformers.js) | WebLLM usa WebGPU y tiene API compatible con OpenAI; **el *function calling* está "WIP / preliminary support"**; el modelo más chico que lista es Qwen2 0,5B; la primera carga "can take a significant amount of time" | Sin clave, sin costo, privado | Descarga de cientos de MB en el celular, WebGPU no disponible en todos los navegadores, tool use inmaduro en español. **Como "modo offline" a lo más** | verificado: https://github.com/mlc-ai/web-llm ; tamaños: no verificado |
| E. Traductor por reglas, sin LLM | Expresiones regulares o gramática para frases como "batería de 4 horas", "eficiencia 85 %", "si el solar se duplica", "en julio" | Gratis, determinista, comprobable | Frágil fuera de las frases previstas | estimación |

**Recomendación: B + E.** El Worker con Claude Haiku es el camino principal. El traductor por reglas
es el **respaldo** cuando se acaba la cuota, y además sirve de **línea base medible**: "el LLM acierta
los parámetros en el 94 % de las preguntas de prueba, las reglas en el 61 %". Eso es lo que convierte
al chat en un experimento y no en un adorno.

### 3.2 Costo por consulta con Claude Haiku (precios oficiales al 15-dic-2026)

| Modelo | Entrada | Salida | Lectura de caché | Estado / fuente |
|---|---|---|---|---|
| **Claude Haiku 5.5** (`claude-haiku-5-5`, lanzado el 7-oct-2026; prompts ≤ 100k tokens) | US$0,10 / MTok | US$0,50 / MTok | US$0,01 / MTok | verificado: https://platform.claude.com/docs/en/about-claude/pricing ; https://platform.claude.com/docs/en/models/haiku-5-5/overview |
| Claude Haiku 4.5 | US$1 / MTok | US$5 / MTok | US$0,10 / MTok | verificado: misma página |
| Recargo de tool use (prompt de sistema automático) | Haiku 5.5: **286 tokens** (`auto`) o 406 (`any`/`tool`) | | | verificado: misma página |
| Otros datos | Haiku 5.5 usa el tokenizador nuevo (~30 % más tokens que Haiku 4.5 para el mismo texto); caché mínimo de 512 tokens; thinking adaptativo con `effort` (por defecto `medium`); **no hay plan gratis, la compra mínima de créditos es US$5** | | | verificado: mismas páginas |

**Estimación por pregunta** (dos llamadas: una que pide `simular` y otra que explica):
prompt de sistema ~1.200 + herramienta ~400 + 286 + pregunta ~60 → llamada 1 ≈ 1.950 de entrada y ~150
de salida. Llamada 2 ≈ 2.500 de entrada (con un `tool_result` resumido de ~400) y ~250 de salida.
Total ≈ **4.450 de entrada y 400 de salida → Haiku 5.5 ≈ US$0,00065** (≈ US$0,0012 si el thinking
agrega ~1.000 tokens de salida; menos con caché). **≈ US$1 cada 1.000 preguntas.** Con Haiku 4.5 sería
unas 10 veces más (≈ US$0,0065). **Estimación**: hay que medirla con el endpoint de conteo de tokens.

**Límites contra el abuso** (estimación de diseño; cada pieza está documentada arriba):
1. **Tope duro de dinero:** cargar créditos prepagados (mínimo US$5) en un workspace exclusivo para el
   sitio y sin recarga automática. Peor caso: perder US$5. (La recarga automática y los límites de
   gasto por workspace: no verificados.)
2. Worker: modelo, sistema y `tools` **fijos en el servidor** (el cliente solo manda texto y resultados
   de herramientas); `max_tokens` ≤ 600; pregunta ≤ 300 caracteres; ≤ 3 vueltas de herramienta;
   ≤ 6 mensajes por conversación.
3. Turnstile por sesión; rate limit de 5 por 60 s por sesión; contador global diario (p. ej. 500/día)
   en Durable Object. Al llegar al tope, se pasa al traductor por reglas con un aviso.
4. Validar el `tool_result` que reenvía el navegador (rango y forma), porque el cliente puede mentir.
   No es grave: solo engaña a su propia explicación.

### 3.3 Diseño con tool use (el optimizador corre en el navegador)

Es una herramienta de cliente: Claude devuelve un bloque `tool_use`, mi código la ejecuta y responde
con `tool_result`. Con `strict: true` en la definición, **la entrada se ajusta garantizadamente al JSON
Schema**. Verificado: https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools ;
https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use

Flujo: navegador → Worker → Claude → `tool_use: simular{...}` → Worker → **navegador ejecuta el
optimizador** (el mismo código del simulador de la sección 3) → `tool_result` resumido → Worker →
Claude explica → navegador.

```json
{
  "name": "simular",
  "description": "Corre el optimizador de una batería en el SEN con precios históricos. Úsala para toda pregunta numérica. Nunca inventes cifras.",
  "strict": true,
  "input_schema": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "potencia_mw":   {"type": "number", "minimum": 1, "maximum": 500},
      "duracion_h":    {"type": "integer", "enum": [1, 2, 4, 6, 8]},
      "eficiencia":    {"type": "number", "minimum": 0.7, "maximum": 0.95},
      "desde":         {"type": "string", "description": "AAAA-MM-DD"},
      "hasta":         {"type": "string", "description": "AAAA-MM-DD"},
      "barra":         {"type": "string", "enum": ["<barras disponibles>"]},
      "escenario":     {"type": "string", "enum": ["historico", "mas_solar", "menos_spread"]},
      "estrategias":   {"type": "array", "items": {"type": "string", "enum": ["techo", "mia", "regla_simple"]}}
    },
    "required": ["potencia_mw", "duracion_h", "eficiencia", "desde", "hasta", "barra", "escenario", "estrategias"]
  }
}
```

El `tool_result` debe ser **un resumen** (ingreso, capture rate, ciclos, horas típicas de carga y
descarga, comparación con el caso base), no las 8.760 horas: así la llamada 2 sale barata.

### 3.4 Cómo evitar que parezca un "wrapper" (opinión mía, **no verificado** con reclutadores)

1. **El LLM no escribe números.** Escribe con marcadores (`{ingreso_mw_ano}`, `{capture_rate}`) y el
   navegador los reemplaza con los valores del `tool_result`. Una cifra inventada es imposible por
   construcción. Es la idea más vendible de C7.
2. **Mostrar los parámetros interpretados** como chips editables ("100 MW · 4 h · 86 % · jul-2026 ·
   Crucero") con un botón **"abrir en el simulador"** que mueve las barras de la sección 3 (estado en la
   URL). El chat es otra puerta al mismo modelo, no un oráculo.
3. **Una evaluación publicada:** 50–100 preguntas en español con sus parámetros esperados, exactitud
   del LLM vs. el traductor por reglas, casos fuera de alcance que deben rechazarse, y costo medido por
   pregunta. Mostrar la tabla en la página.
4. **Rechazos honestos:** "eso no lo puede responder mi modelo (servicios complementarios, por
   ejemplo)" en vez de improvisar.
5. Mostrar debajo de cada respuesta el costo y la latencia ("0,07 ¢ · 1,8 s") y un enlace a "cómo funciona".
6. Privacidad: no guardar el texto de las preguntas; a lo más contar parámetros agregados.

---

## 4. Recomendación por sección

| # | Sección | Recomendación concreta |
|---|---|---|
| 1 | **Titular con un número** | Un **capture rate**: "Mi estrategia capturó el **X %** de lo que habría ganado alguien que conociera todos los precios de antemano", con una segunda línea en **US$/MW-año** y la regla simple como referencia ("la regla de 'cargar al mediodía y descargar a las 20 h' captura Y %"). Escala del rubro: 38–85 % en ERCOT 2025 (Modo). Fecha y "dato provisorio/definitivo" al lado |
| 2 | **Un día en la vida** | 1 instancia ECharts en SVG con 3 grids alineados (`axisPointer.link 'all'`): (a) **precio** en línea escalonada, (b) **carga/descarga** en barras divergentes (carga negativa, como ERCOT), (c) **nivel** de 0 a 100 % como área, con bandas de mín./máx. al estilo GridStatus. Se abre en **un día real con fecha** (NYT), dibujado completo y atenuado; "Reproducir" pinta hora a hora (~0,5 s cada una) con una línea vertical. Controles HTML: reproducir/pausar, barra de horas, selector de fecha y 4 botones (típico, nublado, mejor, peor), cada uno con una frase de por qué se eligió. Texto fijo encima: "14:00 · precio 0 · cargando 48 MW · 62 %". Debajo, la cuenta del día: "compré a A, vendí a B, perdí C en eficiencia, gané D". Con movimiento reducido: sin reproducción automática |
| 3 | **Simulador** | Estilo Fraunhofer y Victor: pocas barras (potencia, duración de 1–8 h, eficiencia de 75–95 % con **86 % de referencia**, costo de degradación por ciclo, máximo de ciclos por día). **Los números de la prosa se actualizan al mover** y el gráfico es secundario. Resultado instantáneo (si el LP anual no corre en <300 ms en un celular, precalcular una grilla). Estado en la URL para compartir y para que lo use C7. Botón "volver al caso base" |
| 4 | **Curva acumulada** | 3 líneas acumuladas en US$/MW (techo, la mía, regla simple), canvas + agregado diario. **Sombrear la brecha** techo–mía con el truco de serie base transparente + diferencia apilada con `areaStyle` (no verificado). Etiqueta directa al final de cada línea, sin leyenda. "El costo de equivocarse" = brecha en US$ y en %, más un recuadro con los 5 días que más costaron y un enlace a cada uno en la sección 2 |
| 5 | **Preguntas con respuesta en datos** | 4–6 preguntas como títulos ("¿Conviene una batería de 2 o de 4 horas?", "¿Cuánto pierdo en un día nublado?", "¿A qué hora se carga?"). Cada una con **un** gráfico pequeño y una frase con el número. En una, pedir una **predicción antes de revelar** (Distill/NYT). Cada respuesta enlaza a los parámetros en el simulador |
| 6 | **Registro en vivo sellado** | Tabla: fecha, plan publicado (hora de carga/descarga), sello (commit o hash con su hora, enlazado), resultado real, capture rate del día. Primero el resumen ("N días, capture rate mediano Z %") y después la tabla. Separar visualmente lo provisorio de lo definitivo |
| 7 | **Supuestos y límites** | Bloques `<details>` al estilo OWID, cada uno con supuesto, valor, fuente y fecha. Obligatorios: **tomador de precios** (con el dato de Fraunhofer: 20 GW bajan el spread de 130 a 53 €/MWh), solo energía (sin servicios complementarios, potencia de suficiencia ni contratos, como declara Modo en sus índices), conocimiento perfecto del techo, pérdidas por eficiencia, degradación, barra y desacoples, "qué pasaría si, no pronóstico". Encabezado tipo GridStatus: "rarezas de los datos" |
| C7 | **Chat** | Worker en Cloudflare + Haiku 5.5 + herramienta `simular` con `strict` + marcadores numéricos + chips editables + respaldo por reglas + evaluación publicada. Va **al final** de la página o en una subpágina, nunca arriba: la página tiene que funcionar entera sin él |

---

## 5. Qué cambia en el plan

1. **El titular pasa a ser un capture rate** (% del techo) más US$/MW-año, con la regla simple como
   referencia. Hay que definir el techo de forma explícita: LP con conocimiento perfecto, y TB*n* como
   techo simple.
2. **Agregar la regla simple TB*n*** (*n* = duración) como estrategia base: es el estándar del rubro.
3. **Sección 2 en 1 instancia con 3 grids, no 3 gráficos conectados**, con controles HTML. Descartar
   el componente `timeline` para las horas.
4. **El optimizador tiene que correr en el navegador** (JS o WASM) o existir como grilla precalculada:
   lo necesitan la sección 3 y C7. Medir el tiempo en un celular de gama media antes de decidir.
5. **Sección 7: el supuesto de tomador de precios pasa a ser central**, con el resultado de Fraunhofer
   como evidencia. Tal vez agregar un escenario "menos spread" en el simulador.
6. **C7 se vuelve concreto y barato:** Cloudflare Worker (gratis) + Haiku 5.5 (≈ US$1 por 1.000
   preguntas, estimación) + créditos prepagados de US$5 como tope duro. Entregables nuevos: traductor
   por reglas, conjunto de evaluación de 50–100 preguntas y tabla publicada de LLM vs. reglas.
7. Usar `setTheme` de ECharts 6 para claro/oscuro (sin reinicializar) y SVG en los gráficos chicos.
8. Contexto chileno para la introducción: Ember (Chile 7,6 GWh y >10 % de la demanda de 19–21 h en
   H1 2026). Contrastarlo con los datos del Coordinador antes de publicarlo.

## Pendiente de verificar

- Si el binding de rate limit de Cloudflare y Turnstile son gratis en el plan Free.
- Las invocaciones gratis de Vercel Hobby y su restricción comercial.
- Los límites de gasto por workspace y la recarga automática en la consola de Claude.
- Los tamaños de descarga de los modelos de WebLLM y su soporte de WebGPU en celulares.
- `dispatchAction showTip`, `sampling: 'lttb'` y el truco de área apilada para la brecha en ECharts 6 (probar en código).
- Cómo dibuja Modo el capture rate y el revenue stack (muro de pago).
