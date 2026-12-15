// npm run eval:rules — corre la línea base por reglas sobre las 80 preguntas y escribe results-rules.json.
// Node ejecuta este .ts directamente (strip de tipos). No llama a ninguna API.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { translateRules } from '../rule-translator.ts';
import { summarize, type EvalFile, type Prediction } from './score.ts';

const DIR = import.meta.dirname;
const file = JSON.parse(readFileSync(join(DIR, 'c7-evals.json'), 'utf8')) as EvalFile;

const t0 = performance.now();
const preds: Prediction[] = file.preguntas.map((q) => {
  const r = translateRules(q.pregunta, file.catalogo);
  if (r.kind === 'rechazar') return { tipo: 'rechazar', escenario: {}, advertencias: [] };
  return { tipo: r.kind, escenario: r.scenario, advertencias: r.warnings.map((w) => w.field) };
});
const ms = performance.now() - t0;

const out = summarize(file, preds, 'reglas', {
  modelo: null,
  nota: 'Las preguntas y las reglas las escribió el mismo autor el 2026-12-15, así que esta exactitud está inflada. '
    + 'La primera corrida dio 97,5 % por pregunta; se corrigió un error real de las reglas (la palabra clave más cercana decide '
    + 'entre desgaste e inversión: c10 y c17). Frases fuera de lo previsto, como "una batería grande" o "que dure toda la noche", '
    + 'las reglas las ignoran sin avisar. Para comparar con el LLM hace falta un set ciego escrito por otra persona.',
  latencia_ms: { total: Math.round(ms * 100) / 100, por_consulta: Math.round((ms / file.preguntas.length) * 1000) / 1000 },
  costo_usd: { total: 0, por_consulta: 0 },
});
writeFileSync(join(DIR, 'results-rules.json'), `${JSON.stringify(out, null, 2)}\n`);

const pct = (x: number) => `${(x * 100).toFixed(1)} %`;
console.log(`Reglas: ${out.n} preguntas`);
console.log(`  exactitud por pregunta: ${pct(out.exactitud_pregunta)}`);
console.log(`  exactitud del tipo (ok/aclarar/rechazar): ${pct(out.exactitud_tipo)}`);
console.log(`  exactitud por campo (preguntas "ok"): ${pct(out.exactitud_campos)}`);
for (const [c, v] of Object.entries(out.por_categoria)) console.log(`  ${c}: ${v.exactas}/${v.n}`);
if (out.fallos.length) console.log(`  fallos: ${out.fallos.map((f) => f.id).join(', ')}`);
console.log('Escrito src/lib/evals/results-rules.json');
