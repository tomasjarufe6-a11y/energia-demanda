# 04 — ¿Grilla precalculada o HiGHS en WebAssembly? (Proyecto C: Optimizador de baterías)

Fecha: 2026-12-15. Convención: **[verificado]** = lo medí o lo ejecuté; **[no verificado]** = viene de documentación o es una estimación sin prueba.

## Resumen

- HiGHS existe en WASM y funciona: paquete npm `highs` 1.16.0 (MIT, trae HiGHS 1.16.0). Lo probé en Node 26 y en un Web Worker compilado con Vite 8 y abierto en Chrome 159 sin interfaz. **[verificado]**
- Su costo es el tamaño: `highs.wasm` pesa 3,99 MB, 1,35 MB con gzip y unos 0,93 MB con brotli. **[verificado]**
- Para este problema, YALPS (4 KB con gzip) resuelve los 365 LP diarios en **36 ms**. HiGHS tarda 204 ms si recibe texto LP y 35 ms con un modelo persistente. Los tres solvers dan el mismo margen (diferencia máxima entre días: 1,3·10⁻⁶ USD). **[verificado]**
- El LP anual de 8 760 h (SoC encadenado) solo lo resuelve HiGHS, en unos 165 ms. YALPS termina en estado `cycled` tras 7,9 s. El encadenamiento sube el margen apenas un **0,04 %**. **[verificado]**
- **Recomendación: híbrido.** Una grilla JSON (≈2–11 KB con gzip por barra y período) da la respuesta instantánea. Además, YALPS corre en un Worker para recalcular el valor exacto con *debounce* y para el "día en la vida". HiGHS no hace falta. Detalle en §4.

---

## 1. Opciones disponibles

Datos del registro npm (`npm view` / `npm search`, consultado el 2026-12-15) y medidos sobre los paquetes instalados:

| Paquete | Versión | Licencia | Qué es | Tamaño en el navegador | Entrada | Estado |
|---|---|---|---|---|---|---|
| [`highs`](https://www.npmjs.com/package/highs) ([lovasoa/highs-js](https://github.com/lovasoa/highs-js)) | 1.16.0 (publicada 2026-11-20) | MIT | HiGHS 1.16.0 (gitHash f3f113d) compilado con Emscripten. LP, MIP y QP convexo | `highs.wasm` 3 985 864 B → **1 354 636 B gzip-9**, 929 002 B brotli. Más `highs.js` 168 KB (39 KB gzip) | Texto **CPLEX LP** (`highs.solve(text)`), o API persistente `createModel` con arreglos dispersos y MPS | **[verificado]** |
| [`@bubblyworld/highs-ts`](https://www.npmjs.com/package/@bubblyworld/highs-ts) | 1.4.1 (2026-09-04) | n/d | Otro build WASM de HiGHS con envoltorio TS, versión de HiGHS más antigua | n/d | n/d | **[no verificado]** |
| [`highs-addon`](https://www.npmjs.com/package/highs-addon) / `highs-solver` | 0.10.3 (2025-08-07) | Apache-2.0 | Enlace **nativo** para Node, 20,7 MB desempaquetado. **No sirve en el navegador** | — | — | metadatos **[verificado]**; no lo probé en navegador |
| Builds WASM oficiales de [ERGO-Code/HiGHS](https://github.com/ERGO-Code/HiGHS) | — | MIT | No encontré ningún paquete npm oficial (`@highs/highs` y `highs-wasm` dan 404). En la práctica, el build de referencia para JS es highs-js | — | — | 404 **[verificado]**; que no haya releases WASM en GitHub **[no verificado]** |
| [`glpk.js`](https://www.npmjs.com/package/glpk.js) ([jvail/glpk.js](https://github.com/jvail/glpk.js)) | 5.0.0 | **GPL-3.0** | GLPK en WASM | `glpk.wasm` 294 KB → 126 KB gzip | Objeto JSON | tamaño **[verificado]**; no medí velocidad. La licencia GPL obliga a publicar el sitio bajo GPL |
| [`javascript-lp-solver`](https://www.npmjs.com/package/javascript-lp-solver) ([JWally/jsLPSolver](https://github.com/JWally/jsLPSolver)) | 1.2.0 | Unlicense | Símplex en JS más un pequeño núcleo WASM SIMD, según su README | `index.browser.mjs` 356 KB → **78 KB gzip** | Objeto JSON | **[verificado]** |
| [`yalps`](https://www.npmjs.com/package/yalps) ([IanManske/YALPS](https://github.com/IanManske/YALPS)) | 0.6.4 | MIT | Reescritura de jsLPSolver en TypeScript, pensada para LP pequeños | `index.min.js` 9,9 KB → **4,1 KB gzip** | Objeto JSON o iterables | **[verificado]** |

### Integración de highs-js con Vite y Astro, y uso en Worker

- `package.json` exporta `highs/runtime` (= `build/highs.wasm`). En Vite, `import wasmUrl from "highs/runtime?url"` y `loadHighs({ locateFile: () => wasmUrl })` emiten el `.wasm` como *asset* con hash (`dist/assets/highs-*.wasm`). **[verificado]**
- Vite advierte que `"node:module" has been externalized for browser compatibility`. Es inofensivo: el build corre bien en Chrome. **[verificado]**
- **Web Worker:** `new Worker(new URL("./solver.worker.js", import.meta.url), { type: "module" })` funciona y el Worker resuelve los LP. **[verificado]** El README dice que el build es de un solo hilo y aconseja usar Workers para no bloquear la interfaz. **[no verificado más allá del README]**
- **Astro:** usa Vite, así que debería funcionar igual (el Worker dentro de un `<script>` de un componente o en una isla). No lo probé en un proyecto Astro. **[no verificado]**
- **GitHub Pages:** no comprobé que sirva `.wasm` con `application/wasm` ni con brotli. Si el MIME no es el correcto, Emscripten debería volver a `WebAssembly.instantiate(ArrayBuffer)`. **[no verificado]**

---

## 2. Prueba real

Entorno: Intel i7-13620H, 16 GB, Windows 11, Node v26.14.0, Chrome 159 sin interfaz (puppeteer-core), Vite 8.4.4. Carpeta temporal: `C:\Users\tomas\AppData\Local\Temp\claude\s\683008281535\scratchpad\highs-test` (scripts `bench.mjs`, `bench2.mjs`, `grid.mjs`, `web/`, `run-browser.mjs`).

**Modelo:** batería tomadora de precios, P = 1 MW, E = 4 MWh, eficiencia ida y vuelta 85 % (η = √0,85 en carga y descarga) y desgaste de 5 USD/MWh descargado. Los precios son sintéticos: 8 760 h con curva de pato, estacionalidad y ruido, con semilla fija. Cada día tiene 72 variables (c, d, s) y 24 igualdades de SoC. Parte con SoC₀ = 0 y el SoC final queda libre (el óptimo termina vacío).

### 2.1 Tiempos (mediana de 7 corridas, Node) **[verificado]**

| Caso | Tiempo | Margen anual (USD/MW) |
|---|---|---|
| HiGHS `solve(textoLP)` × 365 LP diarios | **204 ms** (0,56 ms/LP) | 104 250,59 |
| HiGHS modelo persistente (`changeColsCost` + `run`) × 365 | **35 ms** | 104 250,59 |
| HiGHS, un LP de **8 760 h** (26 280 variables) | **168 ms** (armar el texto: 4 ms) | **104 297,05** |
| jsLPSolver × 365 diarios | 116 ms | 104 250,59 |
| **YALPS × 365 diarios** | **36 ms** | 104 250,59 |
| YALPS, LP de 8 760 h | 7,9 s → estado **`cycled`, sin solución** | — |
| HiGHS / YALPS, 52 LP semanales de 168 h | 127 ms / 176 ms | 104 018,48 (cubre 8 736 h) |
| Carga inicial de HiGHS (`await loadHighs()`) | 22 ms en Node | — |

- **Coincidencia:** los tres solvers dan el mismo margen anual por días. La mayor diferencia entre días contra HiGHS es 1,29·10⁻⁶ USD. **[verificado]**
- **Encadenar el año completo** suma 46 USD/MW-año (+0,04 %) frente a 365 días independientes. Para un portafolio, el LP diario basta. **[verificado con estos precios sintéticos]** Con precios reales que tengan diferencias entre días podría ser mayor. **[no verificado]**
- Ciclos por año: 451,8 en el LP anual y 447,9 en el diario. Son altos porque los precios sintéticos tienen ciclos diarios marcados. **[verificado]**

### 2.2 En el navegador (Chrome 159 sin interfaz, dentro de un Web Worker, build de Vite) **[verificado]**

| | Tiempo |
|---|---|
| Instanciar `highs.wasm` en el Worker (primera carga desde localhost) | 136 ms |
| HiGHS × 365 diarios (texto LP) | 208 ms |
| HiGHS LP de 8 760 h | 167 ms |
| YALPS × 365 diarios | 37 ms |

Los resultados son idénticos a los de Node (104 250,59 / 104 297,05). La limitación de CPU por CDP (×4) no se aplicó al Worker: los tiempos no cambiaron. Por eso **no tengo una medición de móvil**. Con la regla habitual de un móvil medio 3–5× más lento, YALPS quedaría en ≈110–180 ms y HiGHS con texto LP en ≈0,6–1 s. **[no verificado]**

### 2.3 Linealidad en P **[verificado]**

Con H fijo, E = P·H, y el LP es homogéneo en (P, E). P = 50 MW da 5 212 529,25 USD, que dividido por 50 es exactamente 104 250,585 USD/MW, con los mismos ciclos/año (447,9). La barra de potencia no necesita estar en la grilla: se multiplica. Esto vale solo para una batería **tomadora de precios**. Si se modela el impacto en el precio (por ejemplo, P ≥ ~10 % de la demanda de la barra), deja de valer.

### 2.4 Código de prueba mínimo (HiGHS, un día)

```js
import loadHighs from "highs";            // en Vite/Astro: + import wasmUrl from "highs/runtime?url"
const highs = await loadHighs();          //                  loadHighs({ locateFile: () => wasmUrl })
const P = 1, E = 4, ETA = Math.sqrt(0.85), WEAR = 5;
function lpText(p) {                      // p: precios USD/MWh (24 u 8760)
  const obj = [], cons = [], bnds = [];
  p.forEach((x, t) => {
    obj.push(`${(x - WEAR).toFixed(4)} d${t}`, `${(-x).toFixed(4)} c${t}`);
    cons.push(` b${t}: s${t}${t ? ` - s${t - 1}` : ""} - ${ETA} c${t} + ${1 / ETA} d${t} = 0`);
    bnds.push(` 0 <= c${t} <= ${P}`, ` 0 <= d${t} <= ${P}`, ` 0 <= s${t} <= ${E}`);
  });
  return `Maximize\n obj: ${obj.join(" + ").replace(/\+ -/g, "- ")}\nSubject To\n${cons.join("\n")}\nBounds\n${bnds.join("\n")}\nEnd\n`;
}
const r = highs.solve(lpText(prices24), { output_flag: false });
console.log(r.Status, r.ObjectiveValue, r.Columns.d19.Primal);
```

El mismo día con YALPS:

```js
import { solve } from "yalps";
const constraints = {}, variables = {};
prices24.forEach((x, t) => {
  constraints[`b${t}`] = { equal: 0 };
  constraints[`cm${t}`] = { max: P }; constraints[`dm${t}`] = { max: P }; constraints[`sm${t}`] = { max: E };
  variables[`c${t}`] = { m: -x, [`b${t}`]: -ETA, [`cm${t}`]: 1 };
  variables[`d${t}`] = { m: x - WEAR, [`b${t}`]: 1 / ETA, [`dm${t}`]: 1 };
  variables[`s${t}`] = { [`b${t}`]: 1, [`sm${t}`]: 1, ...(t < 23 ? { [`b${t + 1}`]: -1 } : {}) };
});
const r = solve({ direction: "maximize", objective: "m", constraints, variables });
```

---

## 3. Diseño de la opción (a): grilla precalculada

**Ejes**, sin potencia porque escala linealmente:

| Eje | Valores propuestos | n |
|---|---|---|
| Duración H (h) | 1, 2, 3, 4, 5, 6, 7, 8 | 8 |
| Eficiencia RT | 0,70, 0,75, 0,80, 0,85, 0,90, 0,95 | 6 |
| Desgaste (USD/MWh) | 0, 5, 10, 15, 20, 30 | 6 |
| Barra | N_b (por ejemplo, 8–15 barras representativas) | N_b |
| Período | N_p (por ejemplo, años 2019–2025 más "todo") | N_p |

- **Escenarios:** 8 × 6 × 6 = **288 por barra y período**. Con N_b = 10 y N_p = 8 son **23 040** escenarios.
- **Tiempo de precálculo:** medí 288 escenarios en **8,5 s**, unos 30 ms por escenario-año con YALPS en Node. 23 040 escenarios tardarían ≈ 11–12 min en una sola máquina y caben en un workflow de CI. **[verificado el ritmo; el total es una extrapolación]**
- **Qué se guarda por escenario:** margen anual por MW, ciclos/año y % del techo (contra el techo de previsión perfecta). Opcionalmente, 12 márgenes mensuales para el gráfico. Los **años de recuperación** se calculan en el cliente (CAPEX·P·H / margen·P) y no se guardan.
- **Tamaño**, medido con datos sintéticos aleatorios, que comprimen peor que los reales **[verificado]**:
  - solo KPIs: 5,1 KB sin comprimir / **2,3 KB gzip** por barra y período;
  - KPIs + mensual: 23,7 KB / **11 KB gzip** por barra y período;
  - con N_b·N_p = 80 archivos: ≈ 180 KB gzip (solo KPIs) o ≈ 0,9 MB gzip (con mensual) **en total**. Se descarga solo el archivo de la barra y el período elegidos, entre 2 y 11 KB.
- **Interpolación:** trilineal en (H, RT, desgaste) dentro del archivo de cada barra y período. Barra y período son ejes discretos, sin interpolación. Contra la solución exacta en 40 puntos aleatorios fuera de la grilla, el error relativo del margen fue de **mediana 0,27 %, p90 1,44 % y máximo 2,49 %**. **[verificado]** El error se concentra donde el margen es pequeño (desgaste alto con eficiencia baja). Para mostrar en pantalla un valor "≈" basta. Si se quiere < 0,5 % en todo el rango, hay que agregar puntos de desgaste (por ejemplo, 2,5 y 25) o resolver el punto exacto en el navegador (§4).
- Fundamento: el valor óptimo de un LP de maximización es **convexo y lineal por tramos** en un costo de la función objetivo (el desgaste) y **cóncavo y lineal por tramos** en el lado derecho (E = P·H). Por eso la interpolación lineal se equivoca en sentidos predecibles y poco. La eficiencia entra en la matriz y es no lineal, pero suave.

---

## 4. Recomendación: **híbrido, con YALPS en lugar de HiGHS**

1. **Respuesta instantánea con la grilla JSON.** Al mover cualquier barra, la interpolación trilineal da margen, ciclos y % del techo en menos de 1 ms, y la potencia se multiplica. Funciona igual en un móvil lento y sin ningún solver cargado. Al cambiar de barra o período se descargan de 2 a 11 KB.
2. **Valor exacto con *debounce* (~150 ms después de soltar la barra), con YALPS en un Web Worker.** Se descargan los precios horarios de la barra y el período (≈16,5 KB gzip por barra-año, medido con datos aleatorios) y se resuelven los 365 LP diarios: 36–37 ms en escritorio, medido en Node y en un Worker de Chrome, y quizá ≈150 ms en móvil **[no verificado]**. Luego se reemplaza el "≈" por el valor exacto. YALPS pesa **4 KB gzip** frente a **1,35 MB** de HiGHS, y en este problema es igual de rápido o más que HiGHS con texto LP. Da los mismos resultados.
3. **"Un día en la vida"**: un único LP de 24 h que devuelve el perfil horario de carga, descarga y SoC para dibujar en ECharts. Tarda menos de 1 ms con cualquier solver.
4. **HiGHS (WASM) solo si se agrega un modo "año encadenado 8 760 h" o un MIP** (por ejemplo, prohibir cargar y descargar a la vez con binarias, o un número máximo de ciclos con variables enteras). Es el único que resolvió el LP de 8 760 h (≈165 ms). En ese caso debe cargarse de forma diferida (`import()` dinámico dentro del Worker) para que los 1,35 MB no afecten la primera carga. Con estos precios, encadenar el año aportó solo +0,04 %, así que no lo considero necesario para la versión 1.

**Por qué no solo (a):** la interpolación tiene errores de hasta ~2,5 % y no sirve para el perfil horario ni para valores fuera de la grilla, que son baratos de resolver de forma exacta.

**Por qué no solo (b) con HiGHS:** son 1,35 MB gzip para un problema que un solver de 4 KB resuelve en el mismo tiempo. Además, sin grilla, la primera respuesta depende de descargar los precios y el solver.

**Cuidados:**
- Volver a validar la linealidad en P y el cociente de 0,04 % con precios reales del proyecto.
- Fijar la convención del SoC inicial y final por día (en esta prueba: empieza en 0 y el final queda libre) y usar la misma en el precálculo y en el navegador.
- Generar la grilla con el mismo código de LP (YALPS en Node, o HiGHS en Python con `highspy`) para que el "≈" y el valor exacto no se contradigan.

## Fuentes (consultadas el 2026-12-15)

- npm `highs` 1.16.0, README y `types.d.ts` del paquete: https://www.npmjs.com/package/highs · https://github.com/lovasoa/highs-js · demo con Worker: https://lovasoa.github.io/highs-js/extended/ (enlace tomado del README, no lo abrí)
- HiGHS (Universidad de Edimburgo): https://highs.dev/ · https://github.com/ERGO-Code/HiGHS · https://ergo-code.github.io/HiGHS/
- npm `yalps` 0.6.4: https://www.npmjs.com/package/yalps · https://github.com/IanManske/YALPS
- npm `javascript-lp-solver` 1.2.0: https://www.npmjs.com/package/javascript-lp-solver · https://github.com/JWally/jsLPSolver
- npm `glpk.js` 5.0.0: https://www.npmjs.com/package/glpk.js · https://github.com/jvail/glpk.js
- npm `highs-addon` 0.10.3: https://www.npmjs.com/package/highs-addon
- npm `@bubblyworld/highs-ts` 1.4.1: https://www.npmjs.com/package/@bubblyworld/highs-ts
- Vite, módulos externalizados: https://vite.dev/guide/troubleshooting.html#module-externalized-for-browser-compatibility
