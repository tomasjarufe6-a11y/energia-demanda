# Sitio web (Astro + TypeScript + Tailwind + ECharts 6)

Sitio estático del portafolio: portada, **Baterías** (`/baterias/`), **Demanda** (`/demanda/`, en construcción) y
**Fútbol** (`/futbol/`, una página que enlaza al sitio del ensayo). Base `/energia-demanda/` para GitHub Pages.
Reutiliza el sistema de diseño del sitio de fútbol (papel y tinta, Host Grotesk + JetBrains Mono, coma decimal,
claro y oscuro); el color propio de energía es el cobre.

```bash
cd web
npm ci
npm run fixtures   # datos SINTÉTICOS en public/data/bess/ (franja visible en la página)
npm run dev        # http://localhost:4321/energia-demanda/
npm test           # vitest: format.ts y el LP/grilla
npm run build      # astro check + build a dist/
npm run e2e        # Playwright con el Chrome instalado: consola, gráficos, simulador y capturas en test-results/
```

Variables: `BASE_PATH` (por defecto `/energia-demanda/`), `SITE_URL`, `BESS_DATA_DIR` (carpeta alternativa de JSON al construir).

## Piezas

- `src/lib/format.ts`: **único** formato de cifras (coma decimal, `−`, IC entre corchetes, US$, horas, fechas de Chile).
- `src/lib/bess-contracts.ts`: contratos de los JSON (documentados en `src/fixtures/bess/README.md`).
- `src/lib/bess-lp.ts`: LP diario con YALPS + interpolación trilineal de la grilla + años de recuperación. Lo usan
  el Worker y `generate.mjs`.
- `src/workers/bess.worker.ts`: recálculo exacto (365 LP) fuera del hilo principal.
- `src/scripts/day.ts`: "un día en la vida" (1 instancia ECharts, 3 grillas, `axisPointer.link`, reproducir/pausa,
  saltos, `prefers-reduced-motion`). `simulator.ts`: barras → grilla al instante → exacto con debounce; estado en la URL.
  `charts-bess.ts`: curva acumulada y gráficos chicos.

## Para conectar datos reales

Escribir los JSON de `public/data/bess/` desde el exportador de Python con `synthetic: false`, y `audited: true`
solo después de `/auditar`. Ver la lista en el README de fixtures.
