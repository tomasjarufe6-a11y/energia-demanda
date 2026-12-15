// Colores y estilos de los gráficos, leídos de los tokens CSS (se releen al cambiar el tema).
export function css(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

export interface Pal {
  ink: string; muted: string; grid: string; axis: string; raised: string; line: string; bg: string; surface: string;
  discharge: string; charge: string; soc: string; accent: string; mono: string; sans: string;
}

export function palette(): Pal {
  return {
    ink: css('--ink'), muted: css('--muted'), grid: css('--c-grid'), axis: css('--c-axis'), raised: css('--raised'),
    line: css('--line-strong'), bg: css('--bg'), surface: css('--surface'),
    discharge: css('--c-discharge'), charge: css('--c-charge'), soc: css('--c-soc'), accent: css('--accent'),
    mono: '"JetBrains Mono Variable", ui-monospace, monospace',
    sans: getComputedStyle(document.body).fontFamily,
  };
}

export function reducedMotion(): boolean {
  return matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function axis(p: Pal) {
  return {
    axisLine: { lineStyle: { color: p.axis } },
    axisTick: { show: false },
    axisLabel: { color: p.muted, fontFamily: p.mono, fontSize: 11 },
    splitLine: { lineStyle: { color: p.grid } },
    nameTextStyle: { color: p.muted, fontSize: 12, fontFamily: p.sans },
  };
}

export function tooltipBase(p: Pal) {
  return {
    backgroundColor: p.raised, borderColor: p.line, borderWidth: 1, confine: true,
    textStyle: { color: p.ink, fontFamily: p.sans, fontSize: 13 },
    extraCssText: 'box-shadow:none;border-radius:2px;',
  };
}

/** Avisa a quien escucha que el tema cambió (chrome.ts dispara 'themechange'). */
export function onTheme(cb: () => void): void {
  window.addEventListener('themechange', () => requestAnimationFrame(cb));
}

/** Ruta de un JSON de baterías respetando la base del sitio. */
export function dataUrl(file: string): string {
  const base = import.meta.env.BASE_URL.replace(/\/+$/, '');
  return `${base}/data/bess/${file}`;
}

/** Si un JSON cargado en el navegador es sintético, muestra la franja. */
export function flagSynthetic(meta: { synthetic?: boolean } | undefined): void {
  if (!meta?.synthetic) return;
  const wrap = document.querySelector<HTMLElement>('[data-synthetic-wrap]');
  if (wrap) wrap.hidden = false;
}
