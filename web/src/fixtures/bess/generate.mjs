// Genera datos SINTÉTICOS para desarrollar /baterias/ (todos con "synthetic": true).
// Nada de esto es un resultado: precios inventados con forma de "pato" solar, barras y años
// sintéticos. La página muestra la franja "DATOS SINTÉTICOS — de prueba" mientras existan.
//
//   node src/fixtures/bess/generate.mjs              → src/fixtures/bess/data/
//   node src/fixtures/bess/generate.mjs --to-public  → además copia a public/data/bess/
//
// La grilla se calcula con el mismo LP (src/lib/bess-lp.ts, YALPS) que usa el Worker del
// navegador, así el "≈" y el exacto coinciden. Tarda ~1–2 min.
import { mkdirSync, writeFileSync, cpSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runPeriod, perYear, solveDay, settle } from '../../lib/bess-lp.ts';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = join(HERE, 'data');
const PUBLIC = join(HERE, '..', '..', '..', 'public', 'data', 'bess');

// ——— Azar con semilla (mulberry32) ———
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function gauss(r) {
  const u = Math.max(r(), 1e-12), v = r();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
const round = (x, d = 2) => Math.round(x * 10 ** d) / 10 ** d;

function addDays(iso, n) {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

const BUSES = [
  { id: 'sint-norte', name: 'Barra sintética norte', solarDepth: 0.95, evening: 1.15 },
  { id: 'sint-centro', name: 'Barra sintética centro', solarDepth: 0.7, evening: 1.0 },
];
const PERIODS = [
  { id: 'anio-1', label: 'Año sintético 1', start: '2024-01-01', days: 366 },
  { id: 'anio-2', label: 'Año sintético 2', start: '2025-01-01', days: 365 },
];

/** Precios horarios sintéticos (USD/MWh) y un pronóstico con error. */
function synthPrices(bus, period, seed) {
  const r = rng(seed);
  const real = [], forecast = [], cloudy = [];
  const level = period.id === 'anio-1' ? 70 : 62;
  for (let d = 0; d < period.days; d++) {
    const season = 1 + 0.18 * Math.cos(((d - 180) / 365) * 2 * Math.PI); // invierno más caro
    const isCloudy = r() < 0.12;
    cloudy.push(isCloudy);
    const depth = bus.solarDepth * (isCloudy ? 0.35 : 1) * (0.85 + 0.3 * r());
    const dayShock = 1 + 0.12 * gauss(r);
    for (let h = 0; h < 24; h++) {
      const sun = h >= 8 && h <= 18 ? Math.sin(((h - 7.5) / 11) * Math.PI) : 0;
      const eve = Math.exp(-(((h - 20.5) / 2.2) ** 2)) * 0.55 * bus.evening;
      const morn = Math.exp(-(((h - 7) / 1.5) ** 2)) * 0.15;
      let p = level * season * dayShock * (1 - depth * sun + eve + morn) + 4 * gauss(r);
      p = Math.max(0, p);
      real.push(round(p));
      const err = 0.12 * p * gauss(r) + (isCloudy && sun > 0 ? -18 * sun * r() : 0);
      forecast.push(round(Math.max(0, p + err)));
    }
  }
  return { real, forecast, cloudy };
}

function meta() {
  return { schema_version: 1, synthetic: true, audited: false, generated_at: new Date().toISOString(), source_commit: null };
}

const AXES = { duration_h: [1, 2, 3, 4, 5, 6, 7, 8], rte: [0.7, 0.75, 0.8, 0.85, 0.9, 0.95], wear_usd_mwh: [0, 5, 10, 15, 20, 30] };
const DEFAULTS = { power_mw: 9, duration_h: 4, rte: 0.85, wear_usd_mwh: 10, capex_usd_kwh: 180, om_frac_year: 0.02, life_years: 20 };

function write(rel, obj) {
  const p = join(OUT, rel);
  mkdirSync(dirname(p), { recursive: true });
  writeFileSync(p, JSON.stringify(obj));
}

/** Regla simple: carga 4 h en el bloque solar fijo (10–13) y descarga en 19–22. */
function ruleDay(prices, p) {
  const eta = Math.sqrt(p.rte);
  const E = p.power_mw * p.duration_h;
  const charge = new Array(24).fill(0), discharge = new Array(24).fill(0);
  let s = 0;
  for (let h = 10; h < 14; h++) { const c = Math.min(p.power_mw, (E - s) / eta); charge[h] = c; s += eta * c; }
  for (let h = 19; h < 23; h++) { const d = Math.min(p.power_mw, s * eta); discharge[h] = d; s -= d / eta; }
  return settle(prices, { charge, discharge }, p.wear_usd_mwh);
}

rmSync(OUT, { recursive: true, force: true });
const t0 = Date.now();
let seed = 11;
const store = {};
for (const bus of BUSES) {
  for (const period of PERIODS) {
    const { real, forecast, cloudy } = synthPrices(bus, period, seed++);
    store[`${bus.id}_${period.id}`] = { real, forecast, cloudy };
    write(`prices/${bus.id}_${period.id}.json`, { meta: meta(), bus: bus.id, period: period.id, start: period.start, real, forecast });

    const n = AXES.duration_h.length * AXES.rte.length * AXES.wear_usd_mwh.length;
    const margin = new Array(n), ceiling = new Array(n), cycles = new Array(n);
    let i = 0;
    for (const duration_h of AXES.duration_h) for (const rte of AXES.rte) for (const wear_usd_mwh of AXES.wear_usd_mwh) {
      const r = runPeriod(real, forecast, { duration_h, rte, wear_usd_mwh });
      margin[i] = round(perYear(r.margin ?? 0, r.days), 1);
      ceiling[i] = round(perYear(r.ceiling, r.days), 1);
      cycles[i] = round(perYear(r.cycles, r.days), 1);
      i++;
    }
    write(`grid/${bus.id}_${period.id}.json`, {
      meta: meta(), bus: bus.id, period: period.id, soc_convention: 'start-empty-end-free', axes: AXES, margin, ceiling, cycles,
    });
    console.log(`grilla ${bus.id} ${period.id}: ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  }
}

// ——— Un día en la vida, curva acumulada y preguntas (barra y período por defecto) ———
const bus0 = BUSES[0], per0 = PERIODS[1];
const { real, forecast, cloudy } = store[`${bus0.id}_${per0.id}`];
const P = { power_mw: DEFAULTS.power_mw, duration_h: DEFAULTS.duration_h, rte: DEFAULTS.rte, wear_usd_mwh: DEFAULTS.wear_usd_mwh };
const E = P.power_mw * P.duration_h;
const days = [];
const cum = { dates: [], ceiling: [], strategy: [], rule: [] };
let cc = 0, cs = 0, cr = 0;
for (let d = 0; d < per0.days; d++) {
  const date = addDays(per0.start, d);
  const pr = real.slice(d * 24, d * 24 + 24), fc = forecast.slice(d * 24, d * 24 + 24);
  const plan = solveDay(fc, P);
  const st = settle(pr, plan, P.wear_usd_mwh);
  const best = settle(pr, solveDay(pr, P), P.wear_usd_mwh);
  const rule = ruleDay(pr, P);
  days.push({
    date, price: pr, forecast: fc,
    charge: plan.charge.map((v) => round(v, 3)), discharge: plan.discharge.map((v) => round(v, 3)),
    soc: plan.soc.map((v) => round(v / E, 4)),
    bought_usd: round(st.bought), sold_usd: round(st.sold), wear_usd: round(st.wear), margin_usd: round(st.margin), ceiling_usd: round(best.margin),
    _cloudy: cloudy[d],
  });
  cc += best.margin / P.power_mw; cs += st.margin / P.power_mw; cr += rule.margin / P.power_mw;
  cum.dates.push(date); cum.ceiling.push(round(cc, 1)); cum.strategy.push(round(cs, 1)); cum.rule.push(round(cr, 1));
}
const byMargin = [...days].sort((a, b) => a.margin_usd - b.margin_usd);
const median = byMargin[Math.floor(byMargin.length / 2)];
const cloudyDay = days.filter((x) => x._cloudy).sort((a, b) => Math.abs(a.margin_usd - median.margin_usd) - Math.abs(b.margin_usd - median.margin_usd))[0];
const jumps = {
  typical: { date: median.date, why: 'Sintético: el día con el margen mediano del año.' },
  cloudy: { date: cloudyDay.date, why: 'Sintético: un día marcado como nublado; el precio del mediodía no baja tanto.' },
  best: { date: byMargin.at(-1).date, why: 'Sintético: el día de mayor margen del año.' },
  worst: { date: byMargin[0].date, why: 'Sintético: el día de menor margen del año.' },
};
write('days.json', {
  meta: meta(), bus: bus0.id, period: per0.id, battery: P, strategy: 'S4', jumps,
  days: days.map(({ _cloudy, ...rest }) => rest),
});

const costly = days.map((x) => ({ date: x.date, cost_usd_mw: round((x.ceiling_usd - x.margin_usd) / P.power_mw, 1), note: null }))
  .sort((a, b) => b.cost_usd_mw - a.cost_usd_mw).slice(0, 5);
write('cumulative.json', { meta: meta(), bus: bus0.id, period: per0.id, ...cum, costly_days: costly });

// Preguntas: gráficos chicos leídos de la grilla (por MW-año), sin frase de respuesta.
const grid0 = (b, p) => store[`${b}_${p}`];
const durMargins = AXES.duration_h.map((H) => {
  const r = runPeriod(real, forecast, { duration_h: H, rte: P.rte, wear_usd_mwh: P.wear_usd_mwh });
  return round(perYear(r.margin ?? 0, r.days));
});
const busMargins = BUSES.map((b) => {
  const s = grid0(b.id, per0.id);
  const r = runPeriod(s.real, s.forecast, { duration_h: 4, rte: P.rte, wear_usd_mwh: P.wear_usd_mwh });
  return round(perYear(r.margin ?? 0, r.days));
});
const yearMargins = PERIODS.map((p) => {
  const s = grid0(bus0.id, p.id);
  const r = runPeriod(s.real, s.forecast, { duration_h: 4, rte: P.rte, wear_usd_mwh: P.wear_usd_mwh });
  return round(perYear(r.margin ?? 0, r.days));
});
const hourCharge = Array.from({ length: 24 }, (_, h) => round(days.reduce((a, x) => a + (x.charge[h] ?? 0), 0) / days.length, 2));
write('questions.json', {
  meta: meta(),
  questions: [
    { id: 'hora-carga', question: '¿A qué hora se carga la batería?', answer: null, params: null,
      predict: { prompt: 'Antes de mirar: ¿a qué hora crees que carga más?', options: ['De madrugada', 'Al mediodía', 'En la tarde'] },
      chart: { type: 'bar', unit: 'MW', categories: Array.from({ length: 24 }, (_, h) => String(h)), series: [{ name: 'Carga media', values: hourCharge }] } },
    { id: 'duracion', question: '¿Conviene una batería de 2 o de 4 horas?', answer: null, params: { duration_h: 2 }, predict: null,
      chart: { type: 'bar', unit: 'US$/MW-año', categories: AXES.duration_h.map((h) => `${h} h`), series: [{ name: 'Margen', values: durMargins }] } },
    { id: 'barra', question: '¿En qué barra rinde más?', answer: null, params: { bus: BUSES[1].id }, predict: null,
      chart: { type: 'bar', unit: 'US$/MW-año', categories: BUSES.map((b) => b.name), series: [{ name: 'Margen', values: busMargins }] } },
    { id: 'anios', question: '¿Cómo cambió el margen año a año?', answer: null, params: { period: PERIODS[0].id }, predict: null,
      chart: { type: 'bar', unit: 'US$/MW-año', categories: PERIODS.map((p) => p.label), series: [{ name: 'Margen', values: yearMargins }] } },
  ],
});

write('registry.json', {
  meta: meta(), live_since: days[days.length - 10].date,
  entries: days.slice(-10).reverse().map((x, k) => ({
    date: x.date, planned_at: `${addDays(x.date, -1)}T07:17:00-03:00`, commit: null, commit_url: null,
    charge_hours: x.charge.flatMap((v, h) => (v > 0.01 ? [h] : [])), discharge_hours: x.discharge.flatMap((v, h) => (v > 0.01 ? [h] : [])),
    status: k < 2 ? 'pending' : k < 6 ? 'provisional' : 'final',
    margin_usd: k < 2 ? null : x.margin_usd, ceiling_usd: k < 2 ? null : x.ceiling_usd,
  })),
});

write('index.json', {
  meta: meta(),
  buses: BUSES.map(({ id, name }) => ({ id, name })),
  periods: PERIODS.map(({ id, label, start, days: n }) => ({ id, label, start, end: addDays(start, n - 1) })),
  default_bus: bus0.id, default_period: per0.id, defaults: DEFAULTS,
  headline: null,
});

if (process.argv.includes('--to-public')) {
  rmSync(PUBLIC, { recursive: true, force: true });
  mkdirSync(PUBLIC, { recursive: true });
  cpSync(OUT, PUBLIC, { recursive: true });
  console.log(`copiado a ${PUBLIC}`);
}
console.log(`listo en ${((Date.now() - t0) / 1000).toFixed(1)} s`);
