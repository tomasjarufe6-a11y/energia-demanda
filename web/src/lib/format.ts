// Formato único de cifras del sitio (es-CL): coma decimal, punto de miles, signo menos
// tipográfico, espacio fino antes de la unidad e IC entre corchetes. Toda cifra visible pasa por
// aquí (también en los gráficos y en el simulador), y cada función tiene test en format.test.ts.

export const MINUS = '−';
/** Espacio fino no separable entre número y unidad ("48 %", "9 MW"). */
export const NNBSP = ' ';
export const DASH = '—';

const cache = new Map<number, Intl.NumberFormat>();
function nf(digits: number): Intl.NumberFormat {
  let f = cache.get(digits);
  if (!f) {
    f = new Intl.NumberFormat('es-CL', { minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: true });
    cache.set(digits, f);
  }
  return f;
}

function ok(x: number | null | undefined): x is number {
  return x != null && Number.isFinite(x);
}

/** Número con `digits` decimales: 1234.5 → "1.234,5"; −0,0 nunca lleva signo. */
export function fmt(x: number | null | undefined, digits = 1): string {
  if (!ok(x)) return DASH;
  const s = nf(digits).format(Math.abs(x));
  const isZero = !/[1-9]/.test(s);
  return (x < 0 && !isZero ? MINUS : '') + s;
}

/** Con signo explícito (+/−), para diferencias. */
export function fmtSigned(x: number | null | undefined, digits = 1): string {
  if (!ok(x)) return DASH;
  const s = fmt(x, digits);
  return x > 0 && /[1-9]/.test(s) ? `+${s}` : s;
}

/** Entero con punto de miles: 12345 → "12.345". */
export function fmtInt(x: number | null | undefined): string {
  return fmt(x == null ? x : Math.round(x), 0);
}

/** Fracción como porcentaje: 0.482 → "48 %". */
export function pct(p: number | null | undefined, digits = 0): string {
  if (!ok(p)) return DASH;
  return `${fmt(p * 100, digits)}${NNBSP}%`;
}

/** Diferencia en puntos porcentuales: 0.031 → "+3,1 pp". */
export function pp(x: number | null | undefined, digits = 1): string {
  if (!ok(x)) return DASH;
  return `${fmtSigned(x * 100, digits)}${NNBSP}pp`;
}

/** Intervalo de confianza: [−0,2; +1,4]. */
export function ci(lo: number | null | undefined, hi: number | null | undefined, digits = 1, signed = true): string {
  if (!ok(lo) || !ok(hi)) return '';
  const f = signed ? fmtSigned : fmt;
  return `[${f(lo, digits)}; ${f(hi, digits)}]`;
}

/** Número con unidad: unit(9, 'MW') → "9 MW". */
export function unit(x: number | null | undefined, u: string, digits = 0): string {
  if (!ok(x)) return DASH;
  return `${fmt(x, digits)}${NNBSP}${u}`;
}

/** Dólares: 12345.6 → "US$ 12.346"; con signo si `signed`. */
export function usd(x: number | null | undefined, digits = 0, signed = false): string {
  if (!ok(x)) return DASH;
  const s = signed ? fmtSigned(x, digits) : fmt(x, digits);
  const neg = s.startsWith(MINUS) || s.startsWith('+');
  return neg ? `${s[0]}US$${NNBSP}${s.slice(1)}` : `US$${NNBSP}${s}`;
}

/** Montos grandes abreviados: 1_250_000 → "US$ 1,25 M"; 48_300 → "US$ 48,3 mil". */
export function usdCompact(x: number | null | undefined): string {
  if (!ok(x)) return DASH;
  const a = Math.abs(x);
  const sign = x < 0 ? MINUS : '';
  if (a >= 1e6) return `${sign}US$${NNBSP}${fmt(a / 1e6, 2)}${NNBSP}M`;
  if (a >= 1e4) return `${sign}US$${NNBSP}${fmt(a / 1e3, 1)}${NNBSP}mil`;
  return usd(x, 0);
}

/** Años: 7.25 → "7,3 años"; 1 → "1,0 año". */
export function years(x: number | null | undefined, digits = 1): string {
  if (!ok(x)) return DASH;
  const s = fmt(x, digits);
  return `${s}${NNBSP}${s === fmt(1, digits) ? 'año' : 'años'}`;
}

/** Hora del día 0–23 → "14:00". */
export function hourLabel(h: number | null | undefined): string {
  if (!ok(h)) return DASH;
  const k = ((Math.round(h) % 24) + 24) % 24;
  return `${String(k).padStart(2, '0')}:00`;
}

const TZ = 'America/Santiago';

function toDate(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const d = new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso);
  return Number.isNaN(d.getTime()) ? null : d;
}

/** "13 de diciembre de 2026". */
export function longDate(iso: string | null | undefined): string {
  const d = toDate(iso);
  if (!d) return DASH;
  return new Intl.DateTimeFormat('es-CL', { day: 'numeric', month: 'long', year: 'numeric', timeZone: TZ }).format(d);
}

/** "dom 13 dic 2026". */
export function dayLabel(iso: string | null | undefined): string {
  const d = toDate(iso);
  if (!d) return DASH;
  return new Intl.DateTimeFormat('es-CL', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: TZ })
    .format(d).replace(/\./g, '').replace(/,/g, '');
}

/** "13 dic". */
export function shortDay(iso: string | null | undefined): string {
  const d = toDate(iso);
  if (!d) return DASH;
  return new Intl.DateTimeFormat('es-CL', { day: 'numeric', month: 'short', timeZone: TZ }).format(d).replace(/\./g, '');
}

/** "13 dic 2026, 09:00" en hora de Chile. */
export function stamp(iso: string | null | undefined): string {
  const d = toDate(iso);
  if (!d) return DASH;
  return new Intl.DateTimeFormat('es-CL', {
    day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: TZ,
  }).format(d).replace(/\./g, '');
}

export function shortCommit(c: string | null | undefined): string {
  if (!c) return '';
  const m = c.match(/[0-9a-f]{7,40}/i);
  return (m ? m[0] : c).slice(0, 7);
}
