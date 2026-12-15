import { describe, expect, it } from 'vitest';
import { interpGrid, paybackYears, runPeriod, settle, solveDay } from './bess-lp';

const base = { power_mw: 1, duration_h: 2, rte: 0.85, wear_usd_mwh: 10 };

describe('solveDay', () => {
  it('con precio constante no opera', () => {
    const plan = solveDay(new Array(24).fill(50), base);
    expect(plan.status).toBe('optimal');
    expect(plan.charge.every((v) => Math.abs(v) < 1e-9)).toBe(true);
    expect(plan.discharge.every((v) => Math.abs(v) < 1e-9)).toBe(true);
  });

  it('con η = 100 % y κ = 0 iguala el caso analítico chico', () => {
    // 2 h baratas a 10, 2 h caras a 100, batería 1 MW / 2 MWh: compra 2 MWh y vende 2 MWh.
    const prices = [10, 10, 100, 100];
    const plan = solveDay(prices, { power_mw: 1, duration_h: 2, rte: 1, wear_usd_mwh: 0 });
    const s = settle(prices, plan, 0);
    expect(s.margin).toBeCloseTo(180, 6);
  });

  it('respeta los límites y no carga y descarga a la vez', () => {
    const prices = Array.from({ length: 24 }, (_, h) => 40 + 30 * Math.sin((h / 24) * 2 * Math.PI));
    const plan = solveDay(prices, base);
    for (let t = 0; t < 24; t++) {
      expect(plan.soc[t]).toBeGreaterThanOrEqual(-1e-9);
      expect(plan.soc[t]).toBeLessThanOrEqual(2 + 1e-9);
      expect(Math.min(plan.charge[t] ?? 0, plan.discharge[t] ?? 0)).toBeLessThan(1e-9);
    }
  });

  it('el margen escala linealmente con la potencia', () => {
    const prices = Array.from({ length: 24 }, (_, h) => (h >= 10 && h < 16 ? 5 : h >= 19 && h < 23 ? 120 : 60));
    const m1 = settle(prices, solveDay(prices, base), 10).margin;
    const m9 = settle(prices, solveDay(prices, { ...base, power_mw: 9 }), 10).margin;
    expect(Math.abs(m9 - 9 * m1) / (9 * m1)).toBeLessThan(1e-6);
  });
});

describe('runPeriod', () => {
  it('el techo nunca es menor que la estrategia', () => {
    const real = Array.from({ length: 24 * 5 }, (_, i) => 50 + 40 * Math.cos(((i % 24) / 24) * 2 * Math.PI) + (i % 7));
    const fc = real.map((v, i) => v + ((i * 37) % 11) - 5);
    const r = runPeriod(real, fc, { duration_h: 4, rte: 0.85, wear_usd_mwh: 10 });
    expect(r.days).toBe(5);
    expect(r.ceiling).toBeGreaterThanOrEqual((r.margin ?? 0) - 1e-6);
  });
});

describe('interpGrid', () => {
  const g = {
    axes: { duration_h: [1, 2], rte: [0.8, 0.9], wear_usd_mwh: [0, 10] },
    // i = (iDur * 2 + iRte) * 2 + iWear
    margin: [10, 8, 12, 10, 20, 16, 24, 20],
    ceiling: [20, 16, 24, 20, 40, 32, 48, 40],
    cycles: [1, 1, 1, 1, 2, 2, 2, 2],
  };
  it('devuelve el nodo exacto', () => {
    const v = interpGrid(g, 2, 0.9, 10);
    expect(v.margin).toBe(20);
    expect(v.capture).toBeCloseTo(0.5);
    expect(v.outOfRange).toBe(false);
  });
  it('interpola al medio', () => {
    expect(interpGrid(g, 1.5, 0.85, 5).margin).toBeCloseTo(15);
  });
  it('marca lo que está fuera de la grilla', () => {
    expect(interpGrid(g, 1, 0.8, 30).outOfRange).toBe(true);
  });
});

describe('paybackYears', () => {
  it('capex / (margen − O&M)', () => {
    // 1 MW × 4 h × 180 USD/kWh = 720.000; O&M 2 % = 14.400; margen 86.400 → 72.000 neto → 10 años.
    expect(paybackYears(180, 1, 4, 86_400, 0.02)).toBeCloseTo(10);
  });
  it('null si nunca se recupera', () => {
    expect(paybackYears(180, 1, 4, 10_000, 0.02)).toBeNull();
  });
});
