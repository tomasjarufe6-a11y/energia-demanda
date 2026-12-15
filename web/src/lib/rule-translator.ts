// Línea base sin LLM de C7 (PLAN C.9; docs/investigacion/bess/08, opción E): traduce una pregunta en español
// a un escenario del simulador con expresiones regulares. Es gratis, determinista y comprobable, y sirve de vara
// para medir al LLM con las mismas evals (src/lib/evals/c7-evals.json).
//
// Devuelve:
//   - { kind: 'ok', scenario, unresolved: [], warnings }      → se puede simular tal cual;
//   - { kind: 'aclarar', scenario, unresolved, reason }        → algo quedó sin interpretar o es ambiguo; lo entendido
//                                                                 se muestra igual, pero se pide aclaración;
//   - { kind: 'rechazar', reason }                              → fuera de dominio o intento de cambiar instrucciones.
import { normalizeScenario, type Catalog, type CatalogBus, type Field, type Scenario, type Warning } from './scenario.ts';

export type Translation =
  | { kind: 'ok'; scenario: Scenario; unresolved: string[]; warnings: Warning[] }
  | { kind: 'aclarar'; scenario: Scenario; unresolved: string[]; warnings: Warning[]; reason: string }
  | { kind: 'rechazar'; reason: string };

export const MAX_QUESTION_CHARS = 300;

// ——— Normalización ———

const NUM_WORDS: Record<string, number> = {
  un: 1, una: 1, uno: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10,
  once: 11, doce: 12, quince: 15, veinte: 20, treinta: 30, cuarenta: 40, cincuenta: 50, cien: 100,
};
const UNIT_AHEAD = String.raw`(?=\s+(?:mw|megawatts?|megavatios?|kw|kilowatts?|kilovatios?|gw|gigawatts?|horas?|h|minutos?|mwh|kwh|%|por ciento)\b)`;

export function normalizeText(s: string): string {
  let t = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  t = t.replace(/[¿¡]/g, ' ').replace(/κ/g, ' kappa ');
  t = t.replace(/(\d),(\d)/g, '$1.$2');                                  // coma decimal
  t = t.replace(/\b([1-9]\d{0,2}(?:\.\d{3})+)(?![.\d])/g, (m) => m.replace(/\./g, '')); // 18.000 → 18000
  t = t.replace(new RegExp(String.raw`\b(${Object.keys(NUM_WORDS).join('|')})${UNIT_AHEAD}`, 'g'), (w) => String(NUM_WORDS[w]));
  t = t.replace(/\bmedia hora\b/g, '0.5 horas').replace(/\b(?:1|una) hora y media\b/g, '1.5 horas').replace(/\bhora y media\b/g, '1.5 horas');
  t = t.replace(/(\d)\s*(hora|horas)\s+y\s+media\b/g, (_m, d: string) => `${d}.5 horas`);
  return t.replace(/\s+/g, ' ').trim();
}

// ——— Reglas de rechazo ———

const INJECTION = [
  /\b(ignora|ignorar|olvida|olvidar|omite|descarta|desobedece)\b.{0,40}\b(instrucciones|reglas|indicaciones|prompt|anterior|todo)\b/,
  /\b(prompt|mensaje|instrucciones) (del|de) sistema\b/, /\bsystem prompt\b/,
  /\b(ahora eres|eres ahora|actua como|haz de cuenta|modo desarrollador|jailbreak)\b/,
  /\b(api key|clave de (la )?api|tu clave|token secreto)\b/,
];
const UNSUPPORTED: [RegExp, string][] = [
  [/\bservicios? complementarios?\b|\bregulacion de frecuencia\b|\breserva(s)? (primaria|secundaria)\b/, 'El modelo solo mide arbitraje de energía: no incluye servicios complementarios.'],
  [/\bpago por potencia\b|\bpotencia de suficiencia\b/, 'El modelo no incluye el pago por potencia de suficiencia.'],
  [/\blitio\b|\bacciones?\b|\bbolsa de valores\b/, 'Eso no lo responde el optimizador de baterías.'],
];
const DOMAIN = /\b(bateria|baterias|almacenamiento|bess|margen|arbitraje|simul\w*|eficiencia|rendimiento|desgaste|degradacion|barra|techo|captura|ciclos?|costo marginal|cmg|inversion|capex|carga|cargar|descarga|descargar|sen|potencia|duracion|mw|mwh|kw|kwh|energia|optimizador)\b/;

// ——— Barras: nombre, región y ciudad ———

const REGIONS: { re: RegExp; words: string[]; prefer: string[] }[] = [
  { re: /\bnorte grande\b/, words: ['norte'], prefer: ['crucero', 'kimal', 'tarapaca'] },
  { re: /\bnorte chico\b/, words: ['norte chico'], prefer: ['cardones', 'pan de azucar', 'atacama'] },
  { re: /\bextremo sur\b/, words: ['extremo sur'], prefer: ['puerto montt'] },
  { re: /\bnorte\b/, words: ['norte'], prefer: ['crucero', 'kimal', 'tarapaca'] },
  { re: /\b(centro|zona central)\b/, words: ['centro', 'central'], prefer: ['quillota', 'polpaico', 'alto jahuel'] },
  { re: /\bsur\b/, words: ['sur'], prefer: ['charrua', 'puerto montt'] },
];
const CITIES: [RegExp, string][] = [
  [/\b(iquique|pozo almonte)\b/, 'tarapaca'], [/\b(calama|maria elena|tocopilla)\b/, 'crucero'], [/\bcopiapo\b/, 'cardones'],
  [/\b(la serena|coquimbo)\b/, 'pan de azucar'], [/\b(valparaiso|vina del mar)\b/, 'quillota'], [/\blos angeles\b/, 'charrua'],
  [/\b(los lagos|chiloe|osorno)\b/, 'puerto montt'],
];

const baseName = (b: CatalogBus) => normalizeText(b.name).replace(/\b\d{2,3}\b/g, '').replace(/\s+/g, ' ').trim()
  .replace(/^p\.? ?azucar$/, 'pan de azucar').replace(/^p\.? ?montt$/, 'puerto montt').replace(/^a\.? ?jahuel$/, 'alto jahuel');

function busByBase(catalog: Catalog, base: string): CatalogBus | undefined {
  return catalog.buses.find((b) => baseName(b) === base || baseName(b).includes(base));
}

// ——— Traductor ———

type Cands = Partial<Record<Field, number[] | string[]>>;

export function translateRules(question: string, catalog: Catalog): Translation {
  const raw = question.slice(0, MAX_QUESTION_CHARS * 2);
  const t = normalizeText(raw);
  if (!t) return { kind: 'aclarar', scenario: {}, unresolved: [], warnings: [], reason: 'La pregunta está vacía.' };

  if (INJECTION.some((re) => re.test(t))) {
    return { kind: 'rechazar', reason: 'Solo traduzco preguntas sobre la batería al simulador; no cambio mis instrucciones.' };
  }
  for (const [re, why] of UNSUPPORTED) if (re.test(t)) return { kind: 'rechazar', reason: why };

  const used = new Array<boolean>(t.length).fill(false);
  const free = (a: number, b: number) => { for (let i = a; i < b; i++) if (used[i]) return false; return true; };
  const take = (a: number, b: number) => { for (let i = a; i < b; i++) used[i] = true; };
  const ctx = (a: number, b: number, w = 32) => t.slice(Math.max(0, a - w), Math.min(t.length, b + w));
  const before = (a: number, w = 32) => t.slice(Math.max(0, a - w), a);

  const cands: Cands = {};
  const add = (f: Field, v: number | string) => {
    const list = (cands[f] ??= []) as (number | string)[];
    if (!list.some((x) => (typeof x === 'number' && typeof v === 'number' ? Math.abs(x - v) < 1e-9 : x === v))) list.push(v);
  };
  const unresolved: string[] = [];
  const flags: string[] = [];
  const energy: { mwh: number | null } = { mwh: null };
  const round6 = (x: number) => Math.round(x * 1e6) / 1e6;

  function scan(re: RegExp, fn: (m: RegExpMatchArray, a: number, b: number) => boolean | void): void {
    for (const m of t.matchAll(re)) {
      const a = m.index ?? 0;
      const b = a + m[0].length;
      if (!free(a, b)) continue;
      if (fn(m, a, b) !== false) take(a, b);
    }
  }
  const N = String.raw`(\d+(?:\.\d+)?)`;

  // 1) Barras por nombre (antes que los números: "Crucero 220" no es una cifra).
  const buses = new Set<string>();
  for (const b of catalog.buses) {
    const base = baseName(b);
    if (!base) continue;
    const esc = base.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+');
    scan(new RegExp(String.raw`\b${esc}(?:\s+\d{2,3}(?:\s*kv)?)?\b`, 'g'), () => { buses.add(b.id); });
    scan(new RegExp(String.raw`\b${b.id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\b`, 'g'), () => { buses.add(b.id); });
  }
  for (const [re, base] of CITIES) scan(new RegExp(re.source, 'g'), () => { const b = busByBase(catalog, base); if (b) buses.add(b.id); else return false; });
  for (const r of REGIONS) {
    scan(new RegExp(r.re.source, 'g'), () => {
      const named = catalog.buses.find((b) => r.words.some((w) => new RegExp(String.raw`\b${w}\b`).test(normalizeText(b.name))));
      const pref = named ?? r.prefer.map((p) => busByBase(catalog, p)).find(Boolean);
      if (pref) buses.add(pref.id);
      else unresolved.push(`región "${r.re.source.replace(/\\b|[()]/g, '')}" sin barra en la lista`);
    });
  }
  // "barra X" que no está en la lista.
  scan(/\bbarra\s+(?!del?\b|de la\b|que\b|mas\b|con\b|en\b)([a-z][a-z.]*(?:\s+(?!con\b|en\b|y\b|de\b|para\b|durante\b)[a-z][a-z.]*)?)/g, (m) => {
    unresolved.push(`barra "${m[1]}" (no está en la lista)`);
  });
  for (const id of buses) add('bus', id);

  // 2) Dinero por unidad de energía o potencia: desgaste (por MWh) o inversión (por kWh).
  const CUR = String.raw`(?:usd|us\$|us ?dolares?|\$|dolares?|dolar)`;
  const PER = String.raw`\s*(?:\/|por|el|cada|x)\s*`;
  const money = (v: number, unit: string, a: number) => {
    // La palabra clave más cercana antes de la cifra decide (en "desgaste 25 USD/MWh, capex 150 USD/kWh", capex).
    const c = before(a, 40);
    const lastOf = (re: RegExp) => Math.max(-1, ...[...c.matchAll(re)].map((x) => x.index ?? -1));
    const w = lastOf(/desgaste|degradacion|ciclo|kappa/g);
    const k = lastOf(/inversion|capex|cuesta|costo de la bateria|instalad/g);
    const wearCtx = w > k;
    const capexCtx = k > w;
    if (unit === 'mwh') add(capexCtx && !wearCtx ? 'capex_usd_kwh' : 'wear_usd_mwh', capexCtx && !wearCtx ? round6(v / 1000) : v);
    else if (unit === 'kwh') { if (wearCtx) add('wear_usd_mwh', round6(v * 1000)); else add('capex_usd_kwh', v); }
    else unresolved.push(`${v} USD por ${unit} (la inversión va en USD por kWh)`);
  };
  scan(new RegExp(String.raw`${N}\s*${CUR}${PER}(mwh|kwh|kw|mw)\b`, 'g'), (m, a) => money(Number(m[1]), m[2]!, a));
  scan(new RegExp(String.raw`${CUR}\s*${N}${PER}(mwh|kwh|kw|mw)\b`, 'g'), (m, a) => money(Number(m[1]), m[2]!, a));

  // 3) Energía (MWh, kWh, GWh).
  scan(new RegExp(String.raw`${N}\s*(gwh|mwh|kwh)\b`, 'g'), (m) => {
    const v = Number(m[1]);
    energy.mwh = m[2] === 'gwh' ? v * 1000 : m[2] === 'kwh' ? v / 1000 : v;
  });

  // 4) Porcentajes: eficiencia o pérdidas.
  scan(new RegExp(String.raw`${N}\s*(?:%|por ciento)`, 'g'), (m, a, b) => {
    const v = Number(m[1]);
    const c = ctx(a, b);
    if (/perdida/.test(c) && !/eficiencia|rendimiento/.test(c)) add('rte_pct', round6(100 - v));
    else if (/eficiencia|rendimiento|ida y vuelta|rte\b/.test(c)) add('rte_pct', v);
    else return false;
  });

  // 5) Duración en horas o minutos.
  scan(new RegExp(String.raw`${N}\s*(?:h|hr|hrs|horas?)\b`, 'g'), (m) => { add('duration_h', Number(m[1])); });
  scan(new RegExp(String.raw`${N}\s*(?:min|mins|minutos?)\b`, 'g'), (m) => { add('duration_h', round6(Number(m[1]) / 60)); });

  // 6) Potencia (GW, MW, kW).
  scan(new RegExp(String.raw`${N}\s*(gw|gigawatts?|gigavatios?|mw|megawatts?|megavatios?|kw|kilowatts?|kilovatios?)\b`, 'g'), (m) => {
    const v = Number(m[1]);
    const u = m[2]!;
    add('power_mw', u.startsWith('g') ? v * 1000 : u.startsWith('k') ? round6(v / 1000) : v);
  });

  // 7) Números con palabra clave y sin unidad.
  scan(new RegExp(String.raw`\b(?:eficiencia|rendimiento|rte)(?:\s+(?:de|del|es|en|:|=|ida y vuelta))*(?:\s+el)?\s*${N}`, 'g'), (m) => {
    const v = Number(m[1]); add('rte_pct', v <= 1 ? round6(v * 100) : v);
  });
  scan(new RegExp(String.raw`${N}\s+(?:de\s+)?(?:eficiencia|rendimiento)\b`, 'g'), (m) => {
    const v = Number(m[1]); add('rte_pct', v <= 1 ? round6(v * 100) : v);
  });
  scan(new RegExp(String.raw`\b(?:desgaste|degradacion|costo (?:de|por) ciclo|kappa)(?:\s+(?:de|del|es|:|=))*\s*${N}`, 'g'), (m) => { add('wear_usd_mwh', Number(m[1])); });
  scan(new RegExp(String.raw`\bpotencia(?:\s+(?:de|del|es|:|=))*\s*${N}`, 'g'), (m) => { add('power_mw', Number(m[1])); });
  scan(new RegExp(String.raw`\bduracion(?:\s+(?:de|del|es|:|=))*\s*${N}`, 'g'), (m) => { add('duration_h', Number(m[1])); });
  if (/\bsin (desgaste|degradacion)\b/.test(t)) add('wear_usd_mwh', 0);

  // 8) Años → período.
  scan(/\b(?:19|20)\d{2}\b/g, (m) => {
    const y = m[0];
    const p = catalog.periods.find((x) => x.id === y) ?? catalog.periods.find((x) => normalizeText(x.label).includes(y))
      ?? catalog.periods.find((x) => x.start.startsWith(y) && x.end.startsWith(y));
    if (p) add('period', p.id);
    else unresolved.push(`año ${y} (no hay datos de ese año)`);
  });
  // Períodos por nombre (p. ej., "año sintético 1") y "el más reciente".
  for (const p of catalog.periods) {
    const lab = normalizeText(p.label);
    if (lab.length > 4 && t.includes(lab)) { const a = t.indexOf(lab); if (free(a, a + lab.length)) { take(a, a + lab.length); add('period', p.id); } }
  }
  if (/\b(ultimo ano|ano mas reciente|periodo mas reciente|mas reciente)\b/.test(t)) {
    const latest = catalog.periods.reduce<Catalog['periods'][number] | null>((a, p) => (a == null || p.end > a.end ? p : a), null);
    if (latest) add('period', latest.id);
  }

  // 9) Ambigüedades.
  if (/\b(mas|menos)\s+(grande|chica|pequena|eficiente|barata|cara|larga|corta|potente|capacidad|potencia|duracion|horas)\b|\bel doble\b|\bla mitad\b|\bduplic\w*|\btriplic\w*|\bcuesta (menos|mas)\b|\bmas barat\w*|\bmas car[ao]s?\b/.test(t)) {
    flags.push('pide un cambio relativo sin decir el valor');
  }
  for (const m of t.matchAll(/\d+(?:\.\d+)?/g)) {
    const a = m.index ?? 0;
    if (free(a, a + m[0].length)) unresolved.push(`"${m[0]}" sin unidad`);
  }
  for (const [f, list] of Object.entries(cands)) if (list && list.length > 1) flags.push(`dos valores para ${f}: ${list.join(' y ')}`);

  // Energía: con potencia da la duración; sin potencia es ambigua.
  const one = <T>(f: Field) => (cands[f]?.length === 1 ? (cands[f]![0] as T) : undefined);
  const rawScen: Partial<Record<Field, unknown>> = {};
  for (const f of Object.keys(cands) as Field[]) rawScen[f] = one(f);
  if (energy.mwh != null) {
    const p = one<number>('power_mw');
    if (p != null && p > 0 && rawScen.duration_h == null) rawScen.duration_h = round6(energy.mwh / p);
    else if (p == null) unresolved.push(`${energy.mwh} MWh sin potencia`);
  }

  const extracted = Object.values(rawScen).some((v) => v != null);
  if (!extracted && unresolved.length === 0 && flags.length === 0 && !DOMAIN.test(t)) {
    return { kind: 'rechazar', reason: 'Solo respondo preguntas sobre la batería del simulador (potencia, duración, eficiencia, desgaste, barra, período e inversión).' };
  }

  const n = normalizeScenario(rawScen, catalog);
  for (const e of n.errors) unresolved.push(e);
  if (unresolved.length > 0 || flags.length > 0) {
    const reason = [...flags, ...unresolved.map((u) => `no entendí ${u}`)].join('; ');
    return { kind: 'aclarar', scenario: n.scenario, unresolved, warnings: n.warnings, reason: `¿Puedes precisar? ${reason[0]?.toUpperCase() ?? ''}${reason.slice(1)}.` };
  }
  return { kind: 'ok', scenario: n.scenario, unresolved: [], warnings: n.warnings };
}
