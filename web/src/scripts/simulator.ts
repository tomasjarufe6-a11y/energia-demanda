// Sección 3, el simulador. Arquitectura híbrida (docs/investigacion/bess/04-highs-wasm.md):
//   1) al mover una barra, interpolación trilineal de la grilla precalculada → respuesta "≈" al instante;
//   2) 150 ms después de dejar de mover, YALPS en un Web Worker resuelve los 365 LP → valor exacto.
// La potencia no entra al LP: el margen escala linealmente con ella. El estado queda en la URL.
import { gridFile, isGrid, pricesFile, type BessGrid, type BessIndex } from '../lib/bess-contracts';
import { interpGrid, paybackYears } from '../lib/bess-lp';
import { fmt, fmtInt, pct, unit, usd, usdCompact, years } from '../lib/format';
import type { SimRequest, SimResponse } from '../workers/bess.worker';
import { dataUrl, flagSynthetic } from './theme';

type Cfg = Pick<BessIndex, 'buses' | 'periods' | 'default_bus' | 'default_period' | 'defaults'>;
interface State { power: number; duration: number; rte: number; wear: number; bus: string; period: string; capex: number }

const DEBOUNCE_MS = 150;

export function mountSimulator(form: HTMLFormElement): void {
  const cfg = JSON.parse(form.dataset.cfg ?? '{}') as Cfg;
  const d = cfg.defaults;
  const base: State = {
    power: d.power_mw, duration: d.duration_h, rte: Math.round(d.rte * 100), wear: d.wear_usd_mwh,
    bus: cfg.default_bus, period: cfg.default_period, capex: d.capex_usd_kwh,
  };
  const el = <T extends HTMLElement>(sel: string) => form.querySelector<T>(sel);
  const input = (name: keyof State) => form.elements.namedItem(name) as HTMLInputElement | HTMLSelectElement | null;
  const res = (k: string) => form.querySelectorAll<HTMLElement>(`[data-res="${k}"]`);
  const setRes = (k: string, v: string) => res(k).forEach((n) => { n.textContent = v; });

  // Estado inicial: URL > valores por defecto.
  const q = new URLSearchParams(location.search);
  const state: State = { ...base };
  for (const k of Object.keys(base) as (keyof State)[]) {
    const v = q.get(`s_${k}`);
    if (v == null) continue;
    if (k === 'bus' || k === 'period') { if (v) (state[k] as string) = v; } else if (Number.isFinite(Number(v))) (state[k] as number) = Number(v);
  }
  if (!cfg.buses.some((b) => b.id === state.bus)) state.bus = base.bus;
  if (!cfg.periods.some((p) => p.id === state.period)) state.period = base.period;

  let grid: BessGrid | null = null;
  let gridKey = '';
  let reqId = 0;
  let timer: number | undefined;
  let worker: Worker | null = null;

  function getWorker(): Worker | null {
    if (worker) return worker;
    try {
      worker = new Worker(new URL('../workers/bess.worker.ts', import.meta.url), { type: 'module' });
      worker.onmessage = (e: MessageEvent<SimResponse>) => onExact(e.data);
    } catch { worker = null; }
    return worker;
  }

  function read(): void {
    for (const k of Object.keys(base) as (keyof State)[]) {
      const i = input(k);
      if (!i) continue;
      if (k === 'bus' || k === 'period') (state[k] as string) = i.value;
      else {
        const n = Number(i.value);
        if (Number.isFinite(n)) (state[k] as number) = n;
      }
    }
  }

  function write(): void {
    for (const k of Object.keys(base) as (keyof State)[]) {
      const i = input(k);
      if (i) i.value = String(state[k]);
    }
    labels();
  }

  function labels(): void {
    const set = (k: string, v: string) => { const o = el<HTMLElement>(`[data-out="${k}"]`); if (o) o.textContent = v; };
    set('power', unit(state.power, 'MW'));
    set('duration', unit(state.duration, 'h'));
    set('rte', pct(state.rte / 100));
    set('wear', unit(state.wear, 'US$/MWh'));
    set('energy', unit(state.power * state.duration, 'MWh'));
  }

  function syncUrl(): void {
    const u = new URL(location.href);
    for (const k of Object.keys(base) as (keyof State)[]) {
      if (state[k] === base[k]) u.searchParams.delete(`s_${k}`);
      else u.searchParams.set(`s_${k}`, String(state[k]));
    }
    history.replaceState(null, '', u);
  }

  /** Pinta el resultado (por MW-año) con la potencia y la inversión del visitante. */
  function show(marginMw: number | null, ceilingMw: number, cycles: number, exact: boolean, note: string): void {
    const P = state.power;
    const capture = marginMw != null && ceilingMw > 0 ? marginMw / ceilingMw : null;
    const approx = exact ? '' : '≈ ';
    setRes('margin', marginMw == null ? '—' : approx + usdCompact(marginMw * P));
    setRes('margin-mw', marginMw == null ? '—' : `${approx}${usd(marginMw)}`);
    setRes('ceiling-mw', `${approx}${usd(ceilingMw)}`);
    setRes('cycles', approx + fmtInt(cycles));
    setRes('capture', capture == null ? '—' : approx + pct(capture));
    const pb = marginMw == null ? null : paybackYears(state.capex, P, state.duration, marginMw * P, d.om_frac_year);
    setRes('payback', pb == null ? 'no se recupera' : pb > d.life_years ? `${approx}${years(pb)} (más que su vida útil)` : approx + years(pb));
    setRes('capex-total', usdCompact(state.capex * 1000 * P * state.duration));
    setRes('mode', note);
    form.dataset.mode = exact ? 'exact' : 'approx';
    const meter = el<HTMLElement>('[data-meter]');
    if (meter) meter.style.width = `${Math.max(0, Math.min(1, capture ?? 0)) * 100}%`;
  }

  function instant(): void {
    if (!grid) { setRes('mode', 'Calculando el valor exacto…'); return; }
    const v = interpGrid(grid, state.duration, state.rte / 100, state.wear);
    show(v.margin, v.ceiling, v.cycles, false,
      v.outOfRange ? 'Fuera de la grilla precalculada: espera el valor exacto.' : 'Aproximado con la grilla precalculada; calculando el exacto…');
  }

  function onExact(r: SimResponse): void {
    if (r.id !== reqId) return; // llegó tarde: ya hay una pregunta más nueva
    if (!r.ok) { setRes('mode', grid ? 'No pude calcular el exacto; queda el aproximado de la grilla.' : 'No pude cargar los precios de esta barra y período.'); return; }
    if (r.synthetic) flagSynthetic({ synthetic: true });
    show(r.margin, r.ceiling, r.cycles, true, `Exacto: ${fmtInt(r.days)} programas lineales resueltos en tu navegador en ${fmt(r.ms, 0)} ms.`);
  }

  function exact(): void {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      const w = getWorker();
      if (!w) { setRes('mode', 'Tu navegador no permite el cálculo exacto; queda el aproximado de la grilla.'); return; }
      const msg: SimRequest = {
        id: ++reqId, pricesUrl: new URL(dataUrl(pricesFile(state.bus, state.period)), location.href).href,
        duration_h: state.duration, rte: state.rte / 100, wear_usd_mwh: state.wear,
      };
      w.postMessage(msg);
    }, DEBOUNCE_MS);
  }

  async function loadGrid(): Promise<void> {
    const key = `${state.bus}_${state.period}`;
    if (key === gridKey) return;
    gridKey = key;
    grid = null;
    try {
      const raw: unknown = await (await fetch(dataUrl(gridFile(state.bus, state.period)))).json();
      if (key !== gridKey) return;
      grid = isGrid(raw) ? raw : null;
      if (grid) flagSynthetic(grid.meta);
    } catch { grid = null; }
  }

  async function update(): Promise<void> {
    read();
    labels();
    syncUrl();
    reqId++; // invalida respuestas exactas anteriores
    await loadGrid();
    instant();
    exact();
  }

  form.addEventListener('input', () => { void update(); });
  form.addEventListener('submit', (e) => e.preventDefault());
  el<HTMLButtonElement>('[data-reset]')?.addEventListener('click', () => {
    Object.assign(state, base);
    write();
    void update();
  });

  // Las preguntas de la sección 5 abren el simulador con sus parámetros.
  window.addEventListener('bess:simulate', (e) => {
    const p = (e as CustomEvent<Partial<{ duration_h: number; rte: number; wear_usd_mwh: number; power_mw: number; bus: string; period: string }>>).detail;
    Object.assign(state, base);
    if (p.duration_h != null) state.duration = p.duration_h;
    if (p.rte != null) state.rte = Math.round(p.rte * 100);
    if (p.wear_usd_mwh != null) state.wear = p.wear_usd_mwh;
    if (p.power_mw != null) state.power = p.power_mw;
    if (p.bus) state.bus = p.bus;
    if (p.period) state.period = p.period;
    write();
    void update();
    form.scrollIntoView({ block: 'start' });
  });

  write();
  void update();
  form.dataset.ready = 'true';
}
