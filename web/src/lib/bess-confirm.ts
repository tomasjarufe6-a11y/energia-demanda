// Configuración confirmatoria de PLAN.md C.10 (fijada el 2026-12-15, antes de descargar precios).
// Solo ella decide los criterios de éxito; todo lo demás que muestra la página es descriptivo.
// El contrato (bess-contracts.ts) todavía no marca la barra confirmatoria: se reconoce por nombre o id.
import type { Bus, Period } from './bess-contracts';

export const CONFIRMATORY = {
  busName: 'Crucero 220',
  /** id_info del Coordinador y slugs posibles del exportador. */
  busIds: ['2061', 'crucero-220', 'crucero_220', 'crucero220', 'crucero'],
  power_mw: 9,
  duration_h: 4,
  rte: 0.85,
  wear_usd_mwh: 10,
  year: 2025,
} as const;

/** Potencia máxima del simulador: sobre 9 MW no hay autodespacho (DS 32/2025, art. 103). */
export const MAX_SELF_DISPATCH_MW = 9;

export function isConfirmatoryBus(b: Pick<Bus, 'id' | 'name'> | null | undefined): boolean {
  if (!b) return false;
  const id = b.id.trim().toLowerCase();
  return (CONFIRMATORY.busIds as readonly string[]).includes(id) || /crucero\s*220/i.test(b.name);
}

/** El período es la prueba final 2025 completa. */
export function isConfirmatoryPeriod(p: Pick<Period, 'start' | 'end'> | null | undefined): boolean {
  return !!p && p.start === `${CONFIRMATORY.year}-01-01` && p.end === `${CONFIRMATORY.year}-12-31`;
}

/** Barra, período, duración, eficiencia y desgaste de la configuración confirmatoria. La potencia no
 *  cambia la captura (el margen escala lineal), así que no entra. */
export function isConfirmatoryConfig(
  bus: Pick<Bus, 'id' | 'name'> | null | undefined, period: Pick<Period, 'start' | 'end'> | null | undefined,
  s: { duration_h: number; rte: number; wear_usd_mwh: number },
): boolean {
  return isConfirmatoryBus(bus) && isConfirmatoryPeriod(period)
    && s.duration_h === CONFIRMATORY.duration_h && Math.abs(s.rte - CONFIRMATORY.rte) < 1e-9 && s.wear_usd_mwh === CONFIRMATORY.wear_usd_mwh;
}

/** El período disponible más reciente (por fecha de término). */
export function latestPeriod<T extends Pick<Period, 'end'>>(ps: T[]): T | null {
  return ps.reduce<T | null>((a, p) => (a == null || p.end > a.end ? p : a), null);
}

export function clampPower(mw: number): number {
  if (!Number.isFinite(mw)) return MAX_SELF_DISPATCH_MW;
  return Math.min(MAX_SELF_DISPATCH_MW, Math.max(1, Math.round(mw)));
}
