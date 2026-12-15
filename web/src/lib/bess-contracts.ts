// Contratos de los JSON de /baterias/ (web/public/data/bess/). Los escribe el exportador del
// proyecto (src/energia/bess/export, pendiente) o, mientras tanto, src/fixtures/bess/generate.mjs
// con "synthetic": true. Documentación para quien exporta: src/fixtures/bess/README.md.
//
// Convenciones comunes:
//   - Montos en USD; potencia en MW; energía en MWh; precios (CMg) en USD/MWh.
//   - Horas 0–23, inicio de intervalo, hora de Chile (America/Santiago). Fechas AAAA-MM-DD.
//   - Fracciones en 0–1 (la web las pasa a %). Nada viene formateado: la web formatea.
//   - `null` = no existe todavía (la web muestra un hueco explícito, nunca un cero).

export const SCHEMA_VERSION = 1 as const;

/** Cabecera de todos los archivos. */
export interface Meta {
  schema_version: typeof SCHEMA_VERSION;
  /** true = datos inventados para desarrollar; la página muestra la franja "DATOS SINTÉTICOS". */
  synthetic: boolean;
  /** true solo si las cifras pasaron por /auditar (auditor-leakage). Sin esto no hay titular. */
  audited: boolean;
  /** ISO 8601 con zona. */
  generated_at: string;
  /** SHA del commit del código que generó el archivo, o null. */
  source_commit: string | null;
}

export interface Bus { id: string; name: string }
export interface Period { id: string; label: string; start: string; end: string }

/** Parámetros de la batería (la potencia escala linealmente; el resto entra al LP). */
export interface BatteryParams {
  power_mw: number;
  duration_h: number;
  /** Eficiencia ida y vuelta AC-AC, 0–1. */
  rte: number;
  /** Desgaste κ en USD por MWh descargado. */
  wear_usd_mwh: number;
}

/** index.json: qué hay, valores por defecto y el titular (si está auditado). */
export interface BessIndex {
  meta: Meta;
  buses: Bus[];
  periods: Period[];
  /** Barra y período que se abren por defecto. */
  default_bus: string;
  default_period: string;
  defaults: BatteryParams & { capex_usd_kwh: number; om_frac_year: number; life_years: number };
  /** null mientras no haya resultado auditado: la web muestra "pendiente de auditoría". */
  headline: Headline | null;
}

export interface Headline {
  /** % del techo capturado por mi estrategia (0–1). */
  capture_rate: number;
  capture_ci: [number, number] | null;
  /** Lo mismo para la regla simple. */
  rule_capture_rate: number;
  /** Margen de mi estrategia en USD/MW-año. */
  margin_usd_mw_year: number;
  /** Margen total en USD para la batería de referencia en el período. */
  margin_usd_total: number;
  bus: string;
  start: string;
  end: string;
  battery: BatteryParams;
  status: 'provisional' | 'final';
}

/** Un día simulado con la batería de referencia. Arreglos de 24 valores (hora 0–23). */
export interface BessDay {
  date: string;
  /** CMg real, USD/MWh. */
  price: number[];
  /** Precio pronosticado con el que se decidió (D−1, compuerta 08:00), o null. */
  forecast: number[] | null;
  /** MW de carga (≥ 0; la web los dibuja hacia abajo). */
  charge: number[];
  /** MW de descarga (≥ 0; hacia arriba). */
  discharge: number[];
  /** Nivel de carga al final de cada hora, 0–1 de la energía útil. */
  soc: number[];
  /** Cuenta del día en USD: compras, ventas, desgaste y margen = ventas − compras − desgaste. */
  bought_usd: number;
  sold_usd: number;
  wear_usd: number;
  margin_usd: number;
  /** Margen del techo (información perfecta) ese día, USD. */
  ceiling_usd: number;
}

export type JumpKey = 'typical' | 'cloudy' | 'best' | 'worst';
export interface Jump { date: string; why: string }

/** days.json: un día en la vida (sección 2). */
export interface BessDays {
  meta: Meta;
  bus: string;
  period: string;
  battery: BatteryParams;
  /** Estrategia con la que se operó (p. ej. "S4"). */
  strategy: string;
  days: BessDay[];
  jumps: Partial<Record<JumpKey, Jump>>;
}

/**
 * grid/{bus}_{period}.json: grilla precalculada del simulador, por MW (P = 1).
 * Índice plano: i = (iDur * rte.length + iRte) * wear.length + iWear.
 */
export interface BessGrid {
  meta: Meta;
  bus: string;
  period: string;
  /** Convención del SoC por día: empieza vacía y el final queda libre. Igual en el navegador. */
  soc_convention: 'start-empty-end-free';
  axes: { duration_h: number[]; rte: number[]; wear_usd_mwh: number[] };
  /** Margen de mi estrategia (planifica con el pronóstico, se liquida con el real), USD/MW-año. */
  margin: number[];
  /** Margen del techo (planifica y liquida con el real), USD/MW-año. */
  ceiling: number[];
  /** Ciclos equivalentes por año (energía descargada / energía útil). */
  cycles: number[];
}

/** prices/{bus}_{period}.json: precios horarios para el recálculo exacto en el Worker. */
export interface BessPrices {
  meta: Meta;
  bus: string;
  period: string;
  /** Primera fecha; cada bloque de 24 valores es un día. */
  start: string;
  real: number[];
  /** Pronóstico de mi estrategia a la compuerta (mismo largo que `real`), o null. */
  forecast: number[] | null;
}

/** cumulative.json: "cuánto habría ganado" (sección 4), acumulado diario en USD/MW. */
export interface BessCumulative {
  meta: Meta;
  bus: string;
  period: string;
  dates: string[];
  ceiling: number[];
  strategy: number[];
  rule: number[];
  /** Los días en que equivocarse costó más (techo − mi estrategia), USD/MW. */
  costly_days: { date: string; cost_usd_mw: number; note: string | null }[];
}

/** Un gráfico chico de barras para una pregunta (sección 5). */
export interface MiniChart {
  type: 'bar' | 'line';
  unit: string;
  categories: string[];
  series: { name: string; values: (number | null)[] }[];
}

/** questions.json: preguntas con respuesta en datos (sección 5). */
export interface BessQuestions {
  meta: Meta;
  questions: {
    id: string;
    question: string;
    /** Frase con la respuesta; null mientras no haya resultado auditado. */
    answer: string | null;
    chart: MiniChart | null;
    /** Parámetros del simulador que reproducen la respuesta. */
    params: Partial<BatteryParams> & { bus?: string; period?: string } | null;
    /** Si se pide al lector que adivine antes de mostrar. */
    predict: { prompt: string; options: string[] } | null;
  }[];
}

/** registry.json: registro en vivo sellado (sección 6). */
export interface BessRegistry {
  meta: Meta;
  /** Primer día del vivo, o null si todavía no empieza. */
  live_since: string | null;
  entries: {
    date: string;
    /** Hora en que se selló el plan (debe ser antes de la compuerta). */
    planned_at: string;
    commit: string | null;
    commit_url: string | null;
    charge_hours: number[];
    discharge_hours: number[];
    status: 'pending' | 'provisional' | 'final';
    margin_usd: number | null;
    ceiling_usd: number | null;
  }[];
}

// ——— Validación mínima en tiempo de ejecución (para no dibujar basura) ———

export function isMeta(x: unknown): x is Meta {
  if (!x || typeof x !== 'object') return false;
  const m = x as Record<string, unknown>;
  return m.schema_version === SCHEMA_VERSION && typeof m.synthetic === 'boolean' && typeof m.audited === 'boolean';
}

export function hasMeta(x: unknown): x is { meta: Meta } {
  return !!x && typeof x === 'object' && isMeta((x as { meta?: unknown }).meta);
}

export function isDays(x: unknown): x is BessDays {
  if (!hasMeta(x)) return false;
  const d = x as unknown as BessDays;
  return Array.isArray(d.days) && d.days.every((day) =>
    typeof day.date === 'string' && [day.price, day.charge, day.discharge, day.soc].every((a) => Array.isArray(a) && a.length === 24));
}

export function isGrid(x: unknown): x is BessGrid {
  if (!hasMeta(x)) return false;
  const g = x as unknown as BessGrid;
  const n = g.axes?.duration_h?.length * g.axes?.rte?.length * g.axes?.wear_usd_mwh?.length;
  return Number.isFinite(n) && n > 0 && g.margin?.length === n && g.ceiling?.length === n && g.cycles?.length === n;
}

export function isPrices(x: unknown): x is BessPrices {
  if (!hasMeta(x)) return false;
  const p = x as unknown as BessPrices;
  return Array.isArray(p.real) && p.real.length % 24 === 0 && (p.forecast === null || p.forecast.length === p.real.length);
}

export function gridFile(bus: string, period: string): string { return `grid/${bus}_${period}.json`; }
export function pricesFile(bus: string, period: string): string { return `prices/${bus}_${period}.json`; }
