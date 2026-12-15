import { describe, expect, it } from 'vitest';
import { clampPower, isConfirmatoryBus, isConfirmatoryConfig, isConfirmatoryPeriod, latestPeriod } from './bess-confirm';

const crucero = { id: '2061', name: 'Crucero 220' };
const quillota = { id: '519', name: 'Quillota 220' };
const p2025 = { id: 'prueba-2025', label: '2025', start: '2025-01-01', end: '2025-12-31' };
const p2026 = { id: 'replica-2026', label: '2026', start: '2026-01-01', end: '2026-11-30' };
const base = { duration_h: 4, rte: 0.85, wear_usd_mwh: 10 };

describe('configuración confirmatoria (PLAN C.10)', () => {
  it('reconoce Crucero 220 por id o por nombre', () => {
    expect(isConfirmatoryBus(crucero)).toBe(true);
    expect(isConfirmatoryBus({ id: 'crucero-220', name: 'Crucero' })).toBe(true);
    expect(isConfirmatoryBus({ id: 'x', name: 'Crucero  220 kV' })).toBe(true);
    expect(isConfirmatoryBus(quillota)).toBe(false);
    expect(isConfirmatoryBus(null)).toBe(false);
  });
  it('solo el año 2025 completo es el período confirmatorio', () => {
    expect(isConfirmatoryPeriod(p2025)).toBe(true);
    expect(isConfirmatoryPeriod(p2026)).toBe(false);
  });
  it('exige barra, período, duración, eficiencia y desgaste', () => {
    expect(isConfirmatoryConfig(crucero, p2025, base)).toBe(true);
    expect(isConfirmatoryConfig(quillota, p2025, base)).toBe(false);
    expect(isConfirmatoryConfig(crucero, p2026, base)).toBe(false);
    expect(isConfirmatoryConfig(crucero, p2025, { ...base, duration_h: 2 })).toBe(false);
    expect(isConfirmatoryConfig(crucero, p2025, { ...base, rte: 0.9 })).toBe(false);
    expect(isConfirmatoryConfig(crucero, p2025, { ...base, wear_usd_mwh: 0 })).toBe(false);
  });
  it('elige el período más reciente por fecha de término', () => {
    expect(latestPeriod([p2025, p2026])?.id).toBe('replica-2026');
    expect(latestPeriod([p2026, p2025])?.id).toBe('replica-2026');
    expect(latestPeriod([])).toBeNull();
  });
  it('la potencia queda entre 1 y 9 MW', () => {
    expect(clampPower(200)).toBe(9);
    expect(clampPower(0)).toBe(1);
    expect(clampPower(4.4)).toBe(4);
    expect(clampPower(Number.NaN)).toBe(9);
  });
});
