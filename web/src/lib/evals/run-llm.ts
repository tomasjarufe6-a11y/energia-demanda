// npm run eval:llm — las mismas 80 preguntas, pero a través del proxy de C7 (Claude Haiku 5.5).
//   C7_PROXY_URL=https://c7-proxy.<cuenta>.workers.dev npm run eval:llm
// Mide exactitud (igual que las reglas), latencia de ida y vuelta (mediana y p95), tokens y costo, y escribe
// results-llm.json. Sin URL no hace nada y sale con código 0 (no rompe el build).
// Gasta dinero de verdad: ~80 consultas, del orden de US$0,02 con los precios de README del proxy.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Field, Scenario, Warning } from '../scenario.ts';
import { quantile, summarize, type EvalFile, type Kind, type Prediction } from './score.ts';

const URL_ = process.env.C7_PROXY_URL ?? process.env.PUBLIC_C7_PROXY_URL ?? '';
if (!URL_) {
  console.log('eval:llm: no hay C7_PROXY_URL (ni PUBLIC_C7_PROXY_URL). El proxy no está desplegado; no corro nada.');
  console.log('Para correrlo: C7_PROXY_URL=https://<tu-worker>.workers.dev npm run eval:llm (ver workers/c7-proxy/README.md).');
  process.exit(0);
}
const ORIGIN = process.env.C7_ORIGIN ?? 'https://tomasjarufe6-a11y.github.io';
const DELAY = Number(process.env.C7_EVAL_DELAY_MS ?? 12_500); // el proxy permite 5 por minuto por IP

const DIR = import.meta.dirname;
const file = JSON.parse(readFileSync(join(DIR, 'c7-evals.json'), 'utf8')) as EvalFile;
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

interface ProxyReply {
  kind?: Kind; scenario?: Scenario; warnings?: Warning[]; error?: string; model?: string; latency_ms?: number; cost_usd?: number;
  usage?: { input_tokens: number; output_tokens: number };
}

async function ask(question: string): Promise<{ reply: ProxyReply; ms: number; status: number }> {
  for (let attempt = 0; ; attempt++) {
    const t0 = performance.now();
    const res = await fetch(URL_, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Origin: ORIGIN },
      body: JSON.stringify({ question, catalog: file.catalogo }),
    });
    const ms = performance.now() - t0;
    const reply = (await res.json().catch(() => ({ error: `HTTP ${res.status}` }))) as ProxyReply;
    if (res.status === 429 && attempt < 2) { await sleep(61_000); continue; }
    return { reply, ms, status: res.status };
  }
}

const preds: Prediction[] = [];
const lat: number[] = [];
const serverLat: number[] = [];
let tin = 0, tout = 0, cost = 0, errors = 0;
let model: string | null = null;
for (const [i, q] of file.preguntas.entries()) {
  const { reply, ms, status } = await ask(q.pregunta);
  if (status !== 200 || !reply.kind) {
    errors++;
    preds.push({ tipo: 'aclarar', escenario: {}, advertencias: [], error: reply.error ?? `HTTP ${status}` });
  } else {
    lat.push(ms);
    if (reply.latency_ms != null) serverLat.push(reply.latency_ms);
    tin += reply.usage?.input_tokens ?? 0;
    tout += reply.usage?.output_tokens ?? 0;
    cost += reply.cost_usd ?? 0;
    model ??= reply.model ?? null;
    preds.push({ tipo: reply.kind, escenario: reply.scenario ?? {}, advertencias: (reply.warnings ?? []).map((w) => w.field as Field) });
  }
  process.stdout.write(`\r${i + 1}/${file.preguntas.length}`);
  if (i < file.preguntas.length - 1) await sleep(DELAY);
}
process.stdout.write('\n');

const ok = lat.length;
const r = (x: number | null, d = 0) => (x == null ? null : Math.round(x * 10 ** d) / 10 ** d);
const out = summarize(file, preds, 'llm', {
  modelo: model,
  proxy: URL_.replace(/^(https?:\/\/[^/]+).*$/, '$1'),
  errores: errors,
  latencia_ms: { mediana: r(quantile(lat, 0.5)), p95: r(quantile(lat, 0.95)), servidor_mediana: r(quantile(serverLat, 0.5)) },
  tokens: { entrada: tin, salida: tout, entrada_por_consulta: r(ok ? tin / ok : null, 1), salida_por_consulta: r(ok ? tout / ok : null, 1) },
  costo_usd: { total: r(cost, 6), por_consulta: r(ok ? cost / ok : null, 7) },
});
writeFileSync(join(DIR, 'results-llm.json'), `${JSON.stringify(out, null, 2)}\n`);
console.log(`LLM (${model}): exactitud por pregunta ${(out.exactitud_pregunta * 100).toFixed(1)} %, por campo ${(out.exactitud_campos * 100).toFixed(1)} %`);
console.log(`  latencia mediana ${out.latencia_ms.mediana} ms, p95 ${out.latencia_ms.p95} ms; costo US$${out.costo_usd.total} (${out.costo_usd.por_consulta} por consulta); errores ${errors}`);
console.log('Escrito src/lib/evals/results-llm.json');
