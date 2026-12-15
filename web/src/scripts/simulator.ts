// Sección 3, el simulador. Arquitectura híbrida (docs/investigacion/bess/04-highs-wasm.md):
//   1) al mover una barra, interpolación trilineal de la grilla precalculada → respuesta "≈" al instante;
//   2) 150 ms después de dejar de mover, YALPS en un Web Worker resuelve los 365 LP → valor exacto.
// La potencia no entra al LP: el margen escala linealmente con ella, de 1 a 9 MW (sobre 9 MW no hay
// autodespacho y la batería movería el precio). El estado queda en la URL.
// Los años de recuperación se muestran dos veces: con el período elegido y con el más reciente, cada uno
// "si se repitiera durante toda la vida útil" (PLAN C.8.3; REVISION I9.4).
import { clampPower, isConfirmatoryConfig, latestPeriod } from '../lib/bess-confirm';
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
  state.power = clampPower(state.power);
  base.power = clampPower(base.power);
  const latest = latestPeriod(cfg.periods);

  let grid: BessGrid | null = null;
  let gridKey = '';
  let reqId = 0;
  let latestReqId = -1;
  let latestSeq = 1_000_000_000;
  let latestGrid: BessGrid | null = null;
  let latestGridKey = '';
  let lastMarginMw: number | null = null;
  let lastExact = false;
  let timer: number | undefined;
  let worker: Worker | null = null;

  function getWorker(): Worker | null {
    if (worker) return worker;
    try {
      worker = new Worker(new URL('../workers/bess.worker.ts', import.meta.url), { type: 'module' });
      worker.onmessage = (e: MessageEvent<SimResponse>) => (e.data.id === latestReqId ? onLatestExact(e.data) : onExact(e.data));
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
    state.power = clampPower(state.power);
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

  const periodOf = (id: string) => cfg.periods.find((p) => p.id === id) ?? null;
  const isLatest = () => !latest || latest.id === state.period;

  function paybackText(marginMw: number | null, approx: string): string {
    if (marginMw == null) return '—';
    const pb = paybackYears(state.capex, state.power, state.duration, marginMw * state.power, d.om_frac_year);
    return pb == null ? 'no se recupera' : pb > d.life_years ? `${approx}${years(pb)} (más que su vida útil)` : approx + years(pb);
  }

  /** Con qué configuración se está mirando: la confirmatoria decide los criterios; el resto es descriptivo. */
  function configBadge(): void {
    const bus = cfg.buses.find((b) => b.id === state.bus) ?? null;
    const ok = isConfirmatoryConfig(bus, periodOf(state.period), { duration_h: state.duration, rte: state.rte / 100, wear_usd_mwh: state.wear });
    form.dataset.confirmatory = String(ok);
    setRes('config', ok ? 'Configuración confirmatoria: esta es la que decide los criterios de éxito.'
      : 'Descriptivo: esta combinación no decide ningún criterio de éxito.');
  }

  /** Los dos cálculos de recuperación: período elegido y período más reciente, cada uno repetido toda la vida útil. */
  function showPayback(latestMarginMw: number | null, latestExact: boolean): void {
    const cur = periodOf(state.period);
    setRes('payback-label', `Si ${cur?.label ?? 'este período'} se repitiera durante toda la vida útil (${d.life_years} años)`);
    setRes('payback', paybackText(lastMarginMw, lastExact ? '' : '≈ '));
    if (isLatest()) {
      setRes('payback-latest-label', `${cur?.label ?? 'Este período'} ya es el más reciente disponible`);
      setRes('payback-latest', paybackText(lastMarginMw, lastExact ? '' : '≈ '));
    } else {
      setRes('payback-latest-label', `Si ${latest?.label ?? 'el período más reciente'}, el más reciente disponible, se repitiera durante toda la vida útil`);
      setRes('payback-latest', paybackText(latestMarginMw, latestExact ? '' : '≈ '));
    }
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
    lastMarginMw = marginMw;
    lastExact = exact;
    if (isLatest()) showPayback(null, false);
    else { setRes('payback-label', `Si ${periodOf(state.period)?.label ?? 'este período'} se repitiera durante toda la vida útil (${d.life_years} años)`); setRes('payback', paybackText(marginMw, approx)); }
    setRes('capex-total', usdCompact(state.capex * 1000 * P * state.duration));
    setRes('mode', note);
    form.dataset.mode = exact ? 'exact' : 'approx';
    const meter = el<HTMLElement>('[data-meter]');
    if (meter) meter.style.width = `${Math.max(0, Math.min(1, capture ?? 0)) * 100}%`;
  }

  function instant(): void {
    if (!isLatest()) {
      if (latestGrid) {
        const lv = interpGrid(latestGrid, state.duration, state.rte / 100, state.wear);
        showPayback(lv.margin, false);
      } else showPayback(null, false);
    }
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

  function onLatestExact(r: SimResponse): void {
    if (!r.ok || isLatest()) return;
    showPayback(r.margin, true);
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
      if (latest && !isLatest()) {
        latestReqId = ++latestSeq; // serie de ids aparte: no invalida la respuesta principal
        w.postMessage({ ...msg, id: latestReqId, pricesUrl: new URL(dataUrl(pricesFile(state.bus, latest.id)), location.href).href } satisfies SimRequest);
      }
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

  async function loadLatestGrid(): Promise<void> {
    if (!latest || isLatest()) return;
    const key = `${state.bus}_${latest.id}`;
    if (key === latestGridKey) return;
    latestGridKey = key;
    latestGrid = null;
    try {
      const raw: unknown = await (await fetch(dataUrl(gridFile(state.bus, latest.id)))).json();
      if (key !== latestGridKey) return;
      latestGrid = isGrid(raw) ? raw : null;
    } catch { latestGrid = null; }
  }

  async function update(): Promise<void> {
    read();
    labels();
    syncUrl();
    reqId++; // invalida respuestas exactas anteriores
    latestReqId = -1;
    configBadge();
    await Promise.all([loadGrid(), loadLatestGrid()]);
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
    if (p.power_mw != null) state.power = clampPower(p.power_mw);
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
