/// <reference lib="webworker" />
// Recalcula el valor exacto del simulador: 365 LP diarios (por MW) con YALPS, fuera del hilo principal.
import { isPrices, type BessPrices } from '../lib/bess-contracts';
import { perYear, runPeriod } from '../lib/bess-lp';

export interface SimRequest { id: number; pricesUrl: string; duration_h: number; rte: number; wear_usd_mwh: number }
export type SimResponse =
  | { id: number; ok: true; margin: number | null; ceiling: number; cycles: number; days: number; ms: number; synthetic: boolean }
  | { id: number; ok: false; error: string };

const cache = new Map<string, Promise<BessPrices>>();

function prices(url: string): Promise<BessPrices> {
  let p = cache.get(url);
  if (!p) {
    p = fetch(url).then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    }).then((raw: unknown) => {
      if (!isPrices(raw)) throw new Error('no cumple el contrato');
      return raw;
    });
    p.catch(() => cache.delete(url));
    cache.set(url, p);
  }
  return p;
}

self.onmessage = async (e: MessageEvent<SimRequest>) => {
  const q = e.data;
  try {
    const pr = await prices(q.pricesUrl);
    const t0 = performance.now();
    const r = runPeriod(pr.real, pr.forecast, { duration_h: q.duration_h, rte: q.rte, wear_usd_mwh: q.wear_usd_mwh });
    const ms = performance.now() - t0;
    const res: SimResponse = {
      id: q.id, ok: true, days: r.days, ms, synthetic: pr.meta.synthetic,
      margin: r.margin == null ? null : perYear(r.margin, r.days), ceiling: perYear(r.ceiling, r.days), cycles: perYear(r.cycles, r.days),
    };
    (self as unknown as Worker).postMessage(res);
  } catch (err) {
    (self as unknown as Worker).postMessage({ id: q.id, ok: false, error: String(err) } satisfies SimResponse);
  }
};
