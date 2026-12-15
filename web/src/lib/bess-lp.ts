// El LP diario de la batería (PLAN.md C.3) con YALPS, y la interpolación de la grilla.
// Lo usan el Web Worker del simulador (navegador) y src/fixtures/bess/generate.mjs (Node), para
// que el valor "≈" de la grilla y el exacto nunca se contradigan. Solo sintaxis de TypeScript
// borrable (Node la ejecuta sin compilar).
//
//   max Σ_t p_t·(d_t − c_t) − κ·Σ_t d_t
//   s_t = s_{t−1} + η_c·c_t − d_t/η_d,  η_c = η_d = √η_rt
//   0 ≤ c_t, d_t ≤ P,  0 ≤ s_t ≤ E = P·H,  s_{−1} = s0 (vacía), final libre.
import { solve } from 'yalps';
import type { BessGrid } from './bess-contracts.ts';

export interface LpParams { power_mw: number; duration_h: number; rte: number; wear_usd_mwh: number }
export interface DayPlan { charge: number[]; discharge: number[]; soc: number[]; status: string }
export interface Settlement { bought: number; sold: number; wear: number; margin: number }

export function solveDay(prices: readonly number[], p: LpParams, s0 = 0): DayPlan {
  const T = prices.length;
  const P = p.power_mw;
  const E = p.power_mw * p.duration_h;
  const eta = Math.sqrt(p.rte);
  const constraints: Record<string, { equal?: number; max?: number }> = {};
  const variables: Record<string, Record<string, number>> = {};
  for (let t = 0; t < T; t++) {
    constraints[`b${t}`] = { equal: t === 0 ? s0 : 0 };
    constraints[`cc${t}`] = { max: P };
    constraints[`cd${t}`] = { max: P };
    constraints[`cs${t}`] = { max: E };
    const price = prices[t] ?? 0;
    variables[`c${t}`] = { m: -price, [`b${t}`]: -eta, [`cc${t}`]: 1 };
    variables[`d${t}`] = { m: price - p.wear_usd_mwh, [`b${t}`]: 1 / eta, [`cd${t}`]: 1 };
    const s: Record<string, number> = { [`b${t}`]: 1, [`cs${t}`]: 1 };
    if (t + 1 < T) s[`b${t + 1}`] = -1;
    variables[`s${t}`] = s;
  }
  const sol = solve({ direction: 'maximize', objective: 'm', constraints, variables });
  const charge = new Array<number>(T).fill(0);
  const discharge = new Array<number>(T).fill(0);
  const soc = new Array<number>(T).fill(0);
  if (sol.status === 'optimal') {
    for (const [k, v] of sol.variables) {
      const t = Number(k.slice(1));
      if (k[0] === 'c') charge[t] = v;
      else if (k[0] === 'd') discharge[t] = v;
      else if (k[0] === 's') soc[t] = v;
    }
  }
  return { charge, discharge, soc, status: sol.status };
}

/** Liquida un plan con los precios reales. */
export function settle(prices: readonly number[], plan: Pick<DayPlan, 'charge' | 'discharge'>, wear: number): Settlement {
  let bought = 0, sold = 0, dis = 0;
  for (let t = 0; t < prices.length; t++) {
    const pr = prices[t] ?? 0;
    bought += pr * (plan.charge[t] ?? 0);
    sold += pr * (plan.discharge[t] ?? 0);
    dis += plan.discharge[t] ?? 0;
  }
  const w = wear * dis;
  return { bought, sold, wear: w, margin: sold - bought - w };
}

export interface YearResult {
  /** USD/MW en el período, mi estrategia (null si no hay pronóstico). */
  margin: number | null;
  /** USD/MW en el período, techo. */
  ceiling: number;
  /** Ciclos equivalentes en el período (con el plan de mi estrategia o, sin pronóstico, el del techo). */
  cycles: number;
  days: number;
}

/** 1 MW, día a día (cada día empieza vacío). Escala linealmente con la potencia. */
export function runPeriod(real: readonly number[], forecast: readonly number[] | null, p: Omit<LpParams, 'power_mw'>): YearResult {
  const q: LpParams = { ...p, power_mw: 1 };
  const days = Math.floor(real.length / 24);
  let margin = 0, ceiling = 0, discharged = 0;
  for (let d = 0; d < days; d++) {
    const r = real.slice(d * 24, d * 24 + 24);
    const best = solveDay(r, q);
    ceiling += settle(r, best, q.wear_usd_mwh).margin;
    if (forecast) {
      const plan = solveDay(forecast.slice(d * 24, d * 24 + 24), q);
      margin += settle(r, plan, q.wear_usd_mwh).margin;
      discharged += plan.discharge.reduce((a, b) => a + b, 0);
    } else {
      discharged += best.discharge.reduce((a, b) => a + b, 0);
    }
  }
  return { margin: forecast ? margin : null, ceiling, cycles: discharged / q.duration_h, days };
}

/** Pasa un total del período a base anual (365 días). */
export function perYear(total: number, days: number): number {
  return days > 0 ? (total * 365) / days : 0;
}

// ——— Grilla precalculada ———

function bracket(axis: readonly number[], x: number): { i: number; t: number; out: boolean } {
  const n = axis.length;
  const first = axis[0] ?? 0;
  const last = axis[n - 1] ?? 0;
  if (n === 1 || x <= first) return { i: 0, t: 0, out: x < first };
  if (x >= last) return { i: n - 2, t: 1, out: x > last };
  let i = 0;
  while (i < n - 2 && (axis[i + 1] ?? 0) < x) i++;
  const a = axis[i] ?? 0, b = axis[i + 1] ?? 1;
  return { i, t: (x - a) / (b - a), out: false };
}

export interface GridValue { margin: number; ceiling: number; cycles: number; capture: number; outOfRange: boolean }

/** Interpolación trilineal en (duración, eficiencia, desgaste); fuera del rango se fija al borde. */
export function interpGrid(g: Pick<BessGrid, 'axes' | 'margin' | 'ceiling' | 'cycles'>, durationH: number, rte: number, wear: number): GridValue {
  const A = g.axes;
  const bd = bracket(A.duration_h, durationH), br = bracket(A.rte, rte), bw = bracket(A.wear_usd_mwh, wear);
  const nR = A.rte.length, nW = A.wear_usd_mwh.length;
  const at = (arr: readonly number[], i: number, j: number, k: number) => arr[(i * nR + j) * nW + k] ?? 0;
  const tri = (arr: readonly number[]) => {
    let v = 0;
    for (const [di, wd] of [[0, 1 - bd.t], [1, bd.t]] as const) {
      if (wd === 0) continue;
      for (const [dj, wr] of [[0, 1 - br.t], [1, br.t]] as const) {
        if (wr === 0) continue;
        for (const [dk, ww] of [[0, 1 - bw.t], [1, bw.t]] as const) {
          if (ww === 0) continue;
          const i = Math.min(bd.i + di, A.duration_h.length - 1);
          const j = Math.min(br.i + dj, nR - 1);
          const k = Math.min(bw.i + dk, nW - 1);
          v += wd * wr * ww * at(arr, i, j, k);
        }
      }
    }
    return v;
  };
  const margin = tri(g.margin), ceiling = tri(g.ceiling), cycles = tri(g.cycles);
  return { margin, ceiling, cycles, capture: ceiling > 0 ? margin / ceiling : 0, outOfRange: bd.out || br.out || bw.out };
}

/** Años para recuperar la inversión: capex / (margen anual − O&M). null si no se recupera. */
export function paybackYears(capexUsdKwh: number, powerMw: number, durationH: number, marginUsdYear: number, omFracYear: number): number | null {
  const capex = capexUsdKwh * 1000 * powerMw * durationH;
  const net = marginUsdYear - omFracYear * capex;
  if (!(capex > 0) || !(net > 0)) return null;
  return capex / net;
}
