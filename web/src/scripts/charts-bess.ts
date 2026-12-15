// Gráficos de /baterias/ que se dibujan con datos leídos al construir (data-payload):
// la curva acumulada (sección 4) y los gráficos chicos de las preguntas (sección 5).
// Se cargan al entrar en pantalla y se repintan al cambiar el tema.
import type { EChartsType } from 'echarts/core';
import type { BessCumulative, MiniChart } from '../lib/bess-contracts';
import { fmt, shortDay, usd } from '../lib/format';
import { axis, onTheme, palette, reducedMotion, tooltipBase, type Pal } from './theme';

type Kind = 'cumulative' | 'mini';

function cumulative(d: BessCumulative, p: Pal, narrow: boolean) {
  const ax = axis(p);
  const gap = d.ceiling.map((c, i) => Math.max(0, c - (d.strategy[i] ?? 0)));
  const end = (name: string, color: string) => (narrow ? { show: false } : {
    show: true, formatter: name, color, fontFamily: p.sans, fontSize: 12, distance: 6,
  });
  return {
    animation: !reducedMotion(),
    aria: { enabled: true, label: { description: 'Margen acumulado por MW: techo, mi estrategia y regla simple, con la brecha entre el techo y mi estrategia sombreada.' } },
    textStyle: { fontFamily: p.sans, color: p.muted },
    grid: { left: 8, right: narrow ? 12 : 110, top: 16, bottom: 8, containLabel: true },
    tooltip: {
      ...tooltipBase(p), trigger: 'axis', axisPointer: { type: 'line', lineStyle: { color: p.axis } },
      formatter: (ps: { dataIndex: number }[]) => {
        const i = ps[0]?.dataIndex ?? 0;
        return `<div style="font-family:${p.mono};font-size:12px">${shortDay(d.dates[i])}</div>`
          + `<div style="color:${p.muted}">Techo ${usd(d.ceiling[i])}/MW</div>`
          + `<div><span style="color:${p.discharge}">●</span> Mi estrategia ${usd(d.strategy[i])}/MW</div>`
          + `<div><span style="color:${p.charge}">●</span> Regla simple ${usd(d.rule[i])}/MW</div>`;
      },
    },
    xAxis: { type: 'category', data: d.dates, boundaryGap: false, ...ax, splitLine: { show: false },
      axisLabel: { ...ax.axisLabel, formatter: (v: string) => shortDay(v), interval: Math.ceil(d.dates.length / (narrow ? 4 : 8)) } },
    yAxis: { type: 'value', ...ax, axisLabel: { ...ax.axisLabel, formatter: (v: number) => (v >= 1000 ? `${fmt(v / 1000, 0)} mil` : fmt(v, 0)) } },
    series: [
      { name: 'base', type: 'line', stack: 'gap', data: d.strategy, showSymbol: false, silent: true, lineStyle: { opacity: 0 }, tooltip: { show: false } },
      { name: 'Brecha', type: 'line', stack: 'gap', data: gap, showSymbol: false, silent: true, lineStyle: { opacity: 0 },
        areaStyle: { color: p.discharge, opacity: 0.14 }, tooltip: { show: false } },
      { name: 'Techo', type: 'line', data: d.ceiling, showSymbol: false, lineStyle: { width: 2, color: p.muted, type: 'dashed' }, endLabel: end('Techo', p.muted) },
      { name: 'Mi estrategia', type: 'line', data: d.strategy, showSymbol: false, lineStyle: { width: 2, color: p.discharge }, endLabel: end('Mi estrategia', p.ink) },
      { name: 'Regla simple', type: 'line', data: d.rule, showSymbol: false, lineStyle: { width: 2, color: p.charge }, endLabel: end('Regla simple', p.ink) },
    ],
  };
}

function mini(m: MiniChart, p: Pal, narrow: boolean) {
  const ax = axis(p);
  const s = m.series[0];
  return {
    animation: !reducedMotion(),
    aria: { enabled: true },
    textStyle: { fontFamily: p.sans, color: p.muted },
    grid: { left: 4, right: 8, top: 12, bottom: 4, containLabel: true },
    tooltip: { ...tooltipBase(p), trigger: 'item', formatter: (x: { name: string; value: number }) => `${x.name}: ${fmt(x.value, 0)} ${m.unit}` },
    xAxis: { type: 'category', data: m.categories, ...ax, splitLine: { show: false },
      axisLabel: { ...ax.axisLabel, interval: m.categories.length > 12 ? (narrow ? 5 : 2) : 0, hideOverlap: m.categories.length > 12, width: m.categories.length <= 4 ? 90 : undefined, overflow: 'break' } },
    yAxis: { type: 'value', splitNumber: 3, ...ax, axisLabel: { ...ax.axisLabel, formatter: (v: number) => (Math.abs(v) >= 1000 ? `${fmt(v / 1000, 0)} mil` : fmt(v, 0)) } },
    series: s ? [{ name: s.name, type: m.type, data: s.values, barMaxWidth: 28, showSymbol: false,
      itemStyle: { color: p.discharge, borderRadius: [3, 3, 0, 0] }, lineStyle: { width: 2, color: p.discharge } }] : [],
  };
}

export function mountCharts(): void {
  const boxes = [...document.querySelectorAll<HTMLElement>('[data-bess-chart]:not([data-mounted])')];
  if (boxes.length === 0) return;
  const charts: { el: HTMLElement; chart: EChartsType; kind: Kind; data: unknown }[] = [];
  const paint = (c: (typeof charts)[number]) => {
    const narrow = c.el.clientWidth < 560;
    const opt = c.kind === 'cumulative' ? cumulative(c.data as BessCumulative, palette(), narrow) : mini(c.data as MiniChart, palette(), narrow);
    c.chart.setOption(opt, { notMerge: true });
  };
  const io = new IntersectionObserver(async (entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      io.unobserve(e.target);
      const el = e.target as HTMLElement;
      const { echarts } = await import('./echarts-setup');
      el.querySelector('[data-chart-fallback]')?.remove();
      const c = { el, chart: echarts.init(el, undefined, { renderer: 'svg' }), kind: el.dataset.bessChart as Kind, data: JSON.parse(el.dataset.payload ?? 'null') };
      charts.push(c);
      paint(c);
      new ResizeObserver(() => c.chart.resize()).observe(el);
      el.dataset.ready = 'true';
    }
  }, { rootMargin: '200px' });
  boxes.forEach((b) => { b.dataset.mounted = 'true'; io.observe(b); });
  onTheme(() => charts.forEach(paint));
}
