// Puntaje de las evals de C7: el mismo para las reglas y para el LLM.
//   - exactitud por pregunta: el tipo (ok / aclarar / rechazar) coincide y, si es "ok", los 7 campos y las
//     advertencias coinciden exactamente (un campo que no se pidió debe quedar vacío);
//   - exactitud por campo: sobre las preguntas cuyo esperado es "ok", cuántas veces acierta cada campo.
import { FIELDS, type Catalog, type Field, type Scenario } from '../scenario.ts';

export type Kind = 'ok' | 'aclarar' | 'rechazar';
export interface EvalItem {
  id: string;
  categoria: string;
  pregunta: string;
  esperado: { tipo: Kind; escenario?: Scenario; advertencias?: Field[] };
}
export interface EvalFile { version: number; catalogo: Catalog; preguntas: EvalItem[] }
export interface Prediction { tipo: Kind; escenario: Scenario; advertencias: Field[]; error?: string }
export interface Scored { id: string; exacta: boolean; tipo: boolean; campos: Record<Field, boolean>; advertencias: boolean }

const eq = (a: unknown, b: unknown) => (typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) < 1e-6 : a === b);

export function scoreOne(item: EvalItem, pred: Prediction): Scored {
  const exp = item.esperado.escenario ?? {};
  const campos = Object.fromEntries(FIELDS.map((f) => [f, eq(exp[f], pred.escenario[f])])) as Record<Field, boolean>;
  const wantW = [...new Set(item.esperado.advertencias ?? [])].sort();
  const gotW = [...new Set(pred.advertencias)].sort();
  const advertencias = JSON.stringify(wantW) === JSON.stringify(gotW);
  const tipo = pred.tipo === item.esperado.tipo;
  const exacta = tipo && (item.esperado.tipo !== 'ok' || (FIELDS.every((f) => campos[f]) && advertencias));
  return { id: item.id, exacta, tipo, campos, advertencias };
}

const r4 = (x: number) => Math.round(x * 1e4) / 1e4;

export function quantile(xs: number[], q: number): number | null {
  if (xs.length === 0) return null;
  const s = [...xs].sort((a, b) => a - b);
  const pos = (s.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return s[lo]! + (s[hi]! - s[lo]!) * (pos - lo);
}

export function summarize<E extends Record<string, unknown>>(file: EvalFile, preds: Prediction[], metodo: string, extra: E = {} as E) {
  const items = file.preguntas;
  const scored = items.map((it, i) => scoreOne(it, preds[i]!));
  const okItems = items.map((it, i) => ({ it, s: scored[i]! })).filter((x) => x.it.esperado.tipo === 'ok');
  const porCampo = Object.fromEntries(FIELDS.map((f) => [f, r4(okItems.filter((x) => x.s.campos[f]).length / Math.max(1, okItems.length))]));
  const camposTot = okItems.reduce((a, x) => a + FIELDS.filter((f) => x.s.campos[f]).length, 0);
  const cats = [...new Set(items.map((i) => i.categoria))];
  const porCategoria = Object.fromEntries(cats.map((c) => {
    const idx = items.map((it, i) => (it.categoria === c ? i : -1)).filter((i) => i >= 0);
    const ex = idx.filter((i) => scored[i]!.exacta).length;
    return [c, { n: idx.length, exactas: ex, exactitud: r4(ex / idx.length) }];
  }));
  const confusion: Record<string, Record<string, number>> = {};
  items.forEach((it, i) => {
    const row = (confusion[it.esperado.tipo] ??= {});
    row[preds[i]!.tipo] = (row[preds[i]!.tipo] ?? 0) + 1;
  });
  return {
    metodo,
    generado: new Date().toISOString(),
    evals: 'src/lib/evals/c7-evals.json',
    n: items.length,
    exactitud_pregunta: r4(scored.filter((s) => s.exacta).length / items.length),
    exactitud_tipo: r4(scored.filter((s) => s.tipo).length / items.length),
    exactitud_campos: r4(camposTot / Math.max(1, okItems.length * FIELDS.length)),
    advertencias_correctas: r4(okItems.filter((x) => x.s.advertencias).length / Math.max(1, okItems.length)),
    por_campo: porCampo,
    por_categoria: porCategoria,
    confusion_tipo: confusion,
    ...extra,
    fallos: items.flatMap((it, i) => (scored[i]!.exacta ? [] : [{
      id: it.id, pregunta: it.pregunta, esperado: it.esperado,
      obtenido: { tipo: preds[i]!.tipo, escenario: preds[i]!.escenario, advertencias: preds[i]!.advertencias, ...(preds[i]!.error ? { error: preds[i]!.error } : {}) },
    }])),
  };
}
