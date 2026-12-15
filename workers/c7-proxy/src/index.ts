// Proxy de C7 en Cloudflare Workers (NO desplegado; ver README.md).
// POST { question, catalog? } → una llamada a Claude Haiku 5.5 con la herramienta `simular` (strict) →
// { kind, scenario, warnings, text con marcadores, usage, cost_usd, latency_ms }.
// El optimizador corre en el navegador: este Worker no calcula ni devuelve cifras del resultado.
import Anthropic from '@anthropic-ai/sdk';
import type { Catalog } from '../../../web/src/lib/scenario.ts';
import { isCatalog, slimCatalog } from '../../../web/src/lib/scenario.ts';
import {
  DailyCounter, MemoryLimiter, MODEL, buildRequest, corsHeaders, costUsd, interpret, parseBody, parseOrigins,
} from './logic.ts';

interface RateLimiter { limit(o: { key: string }): Promise<{ success: boolean }> }
export interface Env {
  /** Secret del Worker (`wrangler secret put ANTHROPIC_API_KEY`). Nunca en el código ni en el sitio. */
  ANTHROPIC_API_KEY: string;
  /** Orígenes permitidos, separados por coma. Por defecto, solo el sitio de GitHub Pages. */
  ALLOWED_ORIGINS?: string;
  /** index.json del sitio, para el catálogo de barras y períodos si el navegador no lo manda. */
  INDEX_URL?: string;
  /** Tope diario de consultas por instancia (respaldo; el tope duro es el saldo prepagado). */
  DAILY_CAP?: string;
  /** Binding de rate limit de Cloudflare (wrangler.toml, [[ratelimits]]). */
  RATE_LIMITER?: RateLimiter;
}

const memLimiter = new MemoryLimiter(5, 60_000);
let daily: DailyCounter | null = null;
let indexCache: { at: number; catalog: Catalog } | null = null;

function json(body: unknown, status: number, cors: Record<string, string> | null): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', ...(cors ?? {}) } });
}

async function catalogFromIndex(env: Env): Promise<Catalog | null> {
  if (indexCache && Date.now() - indexCache.at < 10 * 60_000) return indexCache.catalog;
  if (!env.INDEX_URL) return null;
  try {
    const raw: unknown = await (await fetch(env.INDEX_URL)).json();
    if (!isCatalog(raw, 64)) return null;
    indexCache = { at: Date.now(), catalog: slimCatalog(raw) };
    return indexCache.catalog;
  } catch { return null; }
}

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const cors = corsHeaders(req.headers.get('Origin'), parseOrigins(env.ALLOWED_ORIGINS));
    if (req.method === 'OPTIONS') return new Response(null, { status: cors ? 204 : 403, headers: cors ?? {} });
    if (req.method !== 'POST') return json({ error: 'Solo POST.' }, 405, cors);
    if (!cors) return json({ error: 'Origen no permitido.' }, 403, null);

    // Rate limit por IP: binding de Cloudflare si existe; si no, un contador en memoria por instancia.
    const ip = req.headers.get('CF-Connecting-IP') ?? 'sin-ip';
    const allowed = env.RATE_LIMITER ? (await env.RATE_LIMITER.limit({ key: ip })).success : memLimiter.allow(ip);
    if (!allowed) return json({ error: 'Demasiadas preguntas seguidas. Espera un minuto.' }, 429, { ...cors, 'Retry-After': '60' });
    daily ??= new DailyCounter(Number(env.DAILY_CAP ?? 500) || 500);
    if (!daily.allow()) return json({ error: 'Se acabó la cuota de hoy; el sitio usa el traductor por reglas.' }, 429, cors);

    const parsed = parseBody(await req.text());
    if (!parsed.ok) return json({ error: parsed.error }, parsed.status, cors);
    const catalog = parsed.catalog ?? (await catalogFromIndex(env));
    if (!catalog) return json({ error: 'No tengo la lista de barras y períodos.' }, 400, cors);

    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, maxRetries: 1, timeout: 20_000 });
    const t0 = Date.now();
    try {
      const msg = await client.messages.create(buildRequest(parsed.question, catalog));
      const answer = interpret(msg.content, msg.stop_reason, catalog);
      return json({ ...answer, model: MODEL, usage: msg.usage, cost_usd: costUsd(msg.usage), latency_ms: Date.now() - t0 }, 200, cors);
    } catch (err) {
      // No se reenvía el detalle del error: puede traer información de la cuenta.
      if (err instanceof Anthropic.RateLimitError) return json({ error: 'El modelo está ocupado; usa el traductor por reglas.' }, 503, cors);
      if (err instanceof Anthropic.AuthenticationError) return json({ error: 'El proxy no está configurado.' }, 503, cors);
      if (err instanceof Anthropic.BadRequestError) return json({ error: 'La solicitud al modelo no fue aceptada.' }, 502, cors);
      if (err instanceof Anthropic.APIError) return json({ error: `Error del modelo (${err.status ?? 'sin estado'}).` }, 502, cors);
      return json({ error: 'No pude contactar al modelo.' }, 502, cors);
    }
  },
};
