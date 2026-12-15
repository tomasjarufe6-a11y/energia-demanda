// Esquema de escenario de C7 (PLAN C.9), compartido por el traductor por reglas, el proxy del LLM
// (workers/c7-proxy) y la interfaz en lenguaje natural de /baterias/. Es el mismo espacio del simulador:
// potencia 1–9 MW, duración 1–8 h, eficiencia 70–95 %, desgaste 0–50 USD/MWh, barra y período de la lista
// del contrato (index.json) e inversión opcional. Un campo ausente significa "el valor por defecto".
//
// Dos niveles:
//   - validateScenario: estricto. Cualquier cosa fuera de rango, no entera, desconocida o mal tipada es error.
//   - normalizeScenario: para lo que viene de una pregunta. Redondea y lleva al rango con una advertencia
//     ("pediste 20 MW; el tope es 9 MW"), pero un tipo equivocado o una barra inexistente siguen siendo error.
// Sin dependencias: lo importan Node (evals), Vite (sitio) y esbuild (Worker), por eso las rutas llevan .ts.

export interface CatalogBus { id: string; name: string }
export interface CatalogPeriod { id: string; label: string; start: string; end: string }
/** La parte del index.json que necesita el escenario. */
export interface Catalog { buses: CatalogBus[]; periods: CatalogPeriod[] }

export interface Scenario {
  power_mw?: number;
  duration_h?: number;
  /** Eficiencia ida y vuelta en % (70–95), como la barra del simulador. */
  rte_pct?: number;
  wear_usd_mwh?: number;
  /** id de la barra del contrato. */
  bus?: string;
  /** id del período del contrato. */
  period?: string;
  /** Inversión en USD por kWh instalado (opcional). */
  capex_usd_kwh?: number;
}

export type NumField = 'power_mw' | 'duration_h' | 'rte_pct' | 'wear_usd_mwh' | 'capex_usd_kwh';
export type Field = NumField | 'bus' | 'period';
export const FIELDS: readonly Field[] = ['power_mw', 'duration_h', 'rte_pct', 'wear_usd_mwh', 'bus', 'period', 'capex_usd_kwh'];

interface Limit { min: number; max: number; unit: string; label: string; why?: string }
/** Rangos del simulador (web/src/pages/baterias.astro). Todos los valores son enteros, como los pasos de sus barras. */
export const LIMITS: Record<NumField, Limit> = {
  power_mw: { min: 1, max: 9, unit: 'MW', label: 'La potencia', why: 'sobre 9 MW no hay autodespacho y la batería empezaría a mover el precio' },
  duration_h: { min: 1, max: 8, unit: 'h', label: 'La duración' },
  rte_pct: { min: 70, max: 95, unit: '%', label: 'La eficiencia' },
  wear_usd_mwh: { min: 0, max: 50, unit: 'USD/MWh', label: 'El desgaste' },
  capex_usd_kwh: { min: 1, max: 2000, unit: 'USD/kWh', label: 'La inversión' },
};

export const FIELD_LABEL: Record<Field, string> = {
  power_mw: 'Potencia', duration_h: 'Duración', rte_pct: 'Eficiencia', wear_usd_mwh: 'Desgaste',
  bus: 'Barra', period: 'Período', capex_usd_kwh: 'Inversión',
};

export interface Warning { field: Field; message: string }

export type Validation = { ok: true; scenario: Scenario } | { ok: false; errors: string[] };
export interface Normalized { scenario: Scenario; warnings: Warning[]; errors: string[] }

const isNumField = (k: string): k is NumField => k in LIMITS;
const fmtNum = (x: number) => String(Math.round(x * 1000) / 1000).replace('.', ',');
const withUnit = (x: number, u: string) => (u === '%' ? `${fmtNum(x)} %` : `${fmtNum(x)} ${u}`);

function listIds(xs: { id: string }[]): string { return xs.map((x) => x.id).join(', '); }

/** Validación estricta. Para lo que ya debería estar limpio (URL, chips, tool_result). */
export function validateScenario(raw: unknown, catalog: Catalog): Validation {
  const errors: string[] = [];
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { ok: false, errors: ['El escenario debe ser un objeto.'] };
  const out: Scenario = {};
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (v === undefined || v === null) continue;
    if (isNumField(k)) {
      const L = LIMITS[k];
      if (typeof v !== 'number' || !Number.isFinite(v)) { errors.push(`${L.label} debe ser un número.`); continue; }
      if (!Number.isInteger(v)) { errors.push(`${L.label} debe ser un número entero de ${L.unit} (llegó ${fmtNum(v)}).`); continue; }
      if (v < L.min || v > L.max) { errors.push(`${L.label} debe estar entre ${withUnit(L.min, L.unit)} y ${withUnit(L.max, L.unit)} (llegó ${withUnit(v, L.unit)}).`); continue; }
      out[k] = v;
    } else if (k === 'bus') {
      if (typeof v !== 'string' || !catalog.buses.some((b) => b.id === v)) { errors.push(`La barra «${String(v)}» no está en la lista: ${listIds(catalog.buses)}.`); continue; }
      out.bus = v;
    } else if (k === 'period') {
      if (typeof v !== 'string' || !catalog.periods.some((p) => p.id === v)) { errors.push(`El período «${String(v)}» no está en la lista: ${listIds(catalog.periods)}.`); continue; }
      out.period = v;
    } else errors.push(`Campo desconocido: «${k}».`);
  }
  return errors.length ? { ok: false, errors } : { ok: true, scenario: out };
}

/** Lleva valores pedidos en una pregunta al espacio del simulador, con una advertencia por cada ajuste. */
export function normalizeScenario(raw: Partial<Record<Field, unknown>>, catalog: Catalog): Normalized {
  const scenario: Scenario = {};
  const warnings: Warning[] = [];
  const errors: string[] = [];
  for (const [k, v] of Object.entries(raw)) {
    if (v === undefined || v === null) continue;
    if (isNumField(k)) {
      const L = LIMITS[k];
      if (typeof v !== 'number' || !Number.isFinite(v)) { errors.push(`${L.label} debe ser un número.`); continue; }
      let x = v;
      if (x > L.max) {
        warnings.push({ field: k, message: `Pediste ${withUnit(v, L.unit)}; el tope es ${withUnit(L.max, L.unit)}${L.why ? ` (${L.why})` : ''}. Usé ${withUnit(L.max, L.unit)}.` });
        x = L.max;
      } else if (x < L.min) {
        warnings.push({ field: k, message: `Pediste ${withUnit(v, L.unit)}; el mínimo es ${withUnit(L.min, L.unit)}. Usé ${withUnit(L.min, L.unit)}.` });
        x = L.min;
      } else if (!Number.isInteger(x)) {
        const r = Math.round(x);
        warnings.push({ field: k, message: `El simulador usa pasos enteros: redondeé ${withUnit(v, L.unit)} a ${withUnit(r, L.unit)}.` });
        x = r;
      }
      scenario[k] = x;
    } else if (k === 'bus' || k === 'period') {
      const list: { id: string }[] = k === 'bus' ? catalog.buses : catalog.periods;
      if (typeof v !== 'string' || !list.some((x) => x.id === v)) {
        errors.push(`${k === 'bus' ? 'La barra' : 'El período'} «${String(v)}» no está en la lista: ${listIds(list)}.`);
        continue;
      }
      scenario[k] = v;
    } else errors.push(`Campo desconocido: «${k}».`);
  }
  return { scenario, warnings, errors };
}

/** Lo que espera el evento `bess:simulate` del simulador (eficiencia como fracción). */
export function toSimulatorDetail(s: Scenario): { power_mw?: number; duration_h?: number; rte?: number; wear_usd_mwh?: number; bus?: string; period?: string } {
  const d: ReturnType<typeof toSimulatorDetail> = {};
  if (s.power_mw != null) d.power_mw = s.power_mw;
  if (s.duration_h != null) d.duration_h = s.duration_h;
  if (s.rte_pct != null) d.rte = s.rte_pct / 100;
  if (s.wear_usd_mwh != null) d.wear_usd_mwh = s.wear_usd_mwh;
  if (s.bus) d.bus = s.bus;
  if (s.period) d.period = s.period;
  return d;
}

// ——— Herramienta `simular` para el LLM (tool use con strict) ———

/** Nombres de la herramienta (en español, para el modelo) ↔ campos del escenario. */
export const TOOL_KEYS: Record<Field, string> = {
  power_mw: 'potencia_mw', duration_h: 'duracion_h', rte_pct: 'eficiencia_pct', wear_usd_mwh: 'desgaste_usd_mwh',
  bus: 'barra', period: 'periodo', capex_usd_kwh: 'inversion_usd_kwh',
};

const nullable = (schema: Record<string, unknown>, description: string) => ({ anyOf: [schema, { type: 'null' }], description });

/**
 * JSON Schema de `simular`. Con strict el esquema no admite minimum/maximum, así que los rangos van en la
 * descripción y se aplican después con normalizeScenario (que además advierte). Todo campo es obligatorio
 * y nullable: null = "no lo dijo, usa el valor por defecto".
 */
export function toolInputSchema(catalog: Catalog): { type: 'object'; properties: Record<string, unknown>; required: string[]; additionalProperties: false } {
  const props: Record<string, unknown> = {};
  for (const f of FIELDS) {
    const key = TOOL_KEYS[f];
    if (f === 'bus') {
      props[key] = nullable({ type: 'string', enum: catalog.buses.map((b) => b.id) },
        `id de la barra. Opciones: ${catalog.buses.map((b) => `${b.id} = ${b.name}`).join('; ')}. null si no la dijo.`);
    } else if (f === 'period') {
      props[key] = nullable({ type: 'string', enum: catalog.periods.map((p) => p.id) },
        `id del período. Opciones: ${catalog.periods.map((p) => `${p.id} = ${p.label} (${p.start} a ${p.end})`).join('; ')}. null si no lo dijo.`);
    } else {
      const L = LIMITS[f];
      props[key] = nullable({ type: 'number' },
        `${L.label} en ${L.unit}, rango ${L.min}–${L.max}. Convierte unidades (kW, minutos, fracciones). Si pide algo fuera del rango, pon el valor pedido tal cual: el sistema lo ajusta y avisa. null si no lo dijo.`);
    }
  }
  return { type: 'object', properties: props, required: FIELDS.map((f) => TOOL_KEYS[f]), additionalProperties: false };
}

/** Entrada de la herramienta → campos crudos del escenario (para normalizeScenario). */
export function fromToolInput(input: unknown): Partial<Record<Field, unknown>> {
  const raw: Partial<Record<Field, unknown>> = {};
  if (!input || typeof input !== 'object') return raw;
  const o = input as Record<string, unknown>;
  for (const f of FIELDS) {
    const v = o[TOOL_KEYS[f]];
    if (v !== undefined && v !== null) raw[f] = v;
  }
  return raw;
}

/** Validación de forma de un catálogo que llega desde afuera (p. ej., en el cuerpo de una solicitud). */
export function isCatalog(x: unknown, maxItems = 24): x is Catalog {
  if (!x || typeof x !== 'object') return false;
  const c = x as Record<string, unknown>;
  const idOk = (s: unknown) => typeof s === 'string' && /^[a-z0-9][a-z0-9_-]{0,39}$/i.test(s);
  const txtOk = (s: unknown) => typeof s === 'string' && s.length > 0 && s.length <= 80;
  const dateOk = (s: unknown) => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s);
  return Array.isArray(c.buses) && c.buses.length > 0 && c.buses.length <= maxItems
    && c.buses.every((b) => !!b && typeof b === 'object' && idOk((b as CatalogBus).id) && txtOk((b as CatalogBus).name))
    && Array.isArray(c.periods) && c.periods.length > 0 && c.periods.length <= maxItems
    && c.periods.every((p) => !!p && typeof p === 'object' && idOk((p as CatalogPeriod).id) && txtOk((p as CatalogPeriod).label)
      && dateOk((p as CatalogPeriod).start) && dateOk((p as CatalogPeriod).end));
}

/** Solo lo que el escenario necesita del catálogo (no reenviar más de lo necesario). */
export function slimCatalog(c: Catalog): Catalog {
  return {
    buses: c.buses.map((b) => ({ id: b.id, name: b.name })),
    periods: c.periods.map((p) => ({ id: p.id, label: p.label, start: p.start, end: p.end })),
  };
}
