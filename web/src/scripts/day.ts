// Sección 2, "Un día en la vida de una batería": una sola instancia de ECharts con 3 grillas
// alineadas por hora (precio; carga hacia abajo y descarga hacia arriba; nivel de carga), con
// controles HTML propios. Con movimiento reducido no hay animación: "Reproducir" avanza de a 1 hora.
import type { EChartsType } from 'echarts/core';
import { isDays, type BessDay, type BessDays, type JumpKey } from '../lib/bess-contracts';
import { dayLabel, fmt, hourLabel, pct, unit, usd } from '../lib/format';
import { axis, dataUrl, flagSynthetic, onTheme, palette, reducedMotion, tooltipBase, type Pal } from './theme';
import { paintRange } from './chrome';

const STEP_MS = 420;
const HOURS = Array.from({ length: 24 }, (_, h) => h);

export async function mountDay(root: HTMLElement): Promise<void> {
  const box = root.querySelector<HTMLElement>('[data-day-chart]');
  const playBtn = root.querySelector<HTMLButtonElement>('[data-play]');
  const hourIn = root.querySelector<HTMLInputElement>('[data-hour]');
  const dateIn = root.querySelector<HTMLInputElement>('[data-date]');
  const readout = root.querySelector<HTMLElement>('[data-readout]');
  const live = root.querySelector<HTMLElement>('[data-live]');
  const why = root.querySelector<HTMLElement>('[data-why]');
  const jumps = [...root.querySelectorAll<HTMLButtonElement>('[data-jump]')];
  const now = {
    hour: root.querySelector<HTMLElement>('[data-now-hour]'), act: root.querySelector<HTMLElement>('[data-now-act]'),
    price: root.querySelector<HTMLElement>('[data-now-price]'), soc: root.querySelector<HTMLElement>('[data-now-soc]'),
    cell: root.querySelector<HTMLElement>('[data-now-cell]'),
  };
  const playIcon = root.querySelector<SVGElement>('[data-play-icon]');
  const PLAY = '<path d="M2 1.5v9l8-4.5z" fill="currentColor" />';
  const PAUSE = '<rect x="2" y="1.5" width="2.6" height="9" fill="currentColor"/><rect x="7.4" y="1.5" width="2.6" height="9" fill="currentColor"/>';
  if (!box || !playBtn || !hourIn || !dateIn || !readout) return;

  let data: BessDays;
  try {
    const raw: unknown = await (await fetch(dataUrl(root.dataset.src ?? 'days.json'))).json();
    if (!isDays(raw) || raw.days.length === 0) throw new Error('contrato');
    data = raw;
  } catch {
    box.innerHTML = '<p class="flex h-full items-center justify-center px-6 text-center text-sm text-muted">Los días simulados todavía no existen (falta <code>data/bess/days.json</code>).</p>';
    root.querySelector('[data-day-controls]')?.setAttribute('hidden', '');
    return;
  }
  flagSynthetic(data.meta);

  const byDate = new Map(data.days.map((d) => [d.date, d]));
  const first = data.days[0]!, last = data.days[data.days.length - 1]!;
  dateIn.min = first.date;
  dateIn.max = last.date;
  const P = data.battery.power_mw;
  const E = P * data.battery.duration_h;

  const reduced = reducedMotion();
  if (reduced) playBtn.querySelector('[data-play-label]')!.textContent = 'Avanzar 1 hora';

  const { echarts } = await import('./echarts-setup');
  box.querySelector('[data-chart-fallback]')?.remove();
  const chart: EChartsType = echarts.init(box, undefined, { renderer: 'svg' });
  new ResizeObserver(() => chart.resize()).observe(box);

  const urlDay = new URLSearchParams(location.search).get('dia');
  let day: BessDay = (urlDay && byDate.get(urlDay)) || byDate.get(data.jumps.typical?.date ?? '') || first;
  let hour = 23;
  let playing = false;
  let timer: number | undefined;

  function option(p: Pal) {
    const ax = axis(p);
    const narrow = box!.clientWidth < 560;
    const left = narrow ? 44 : 64;
    const grids = [
      { left, right: 12, top: 26, height: '24%' },
      { left, right: 12, top: '38%', height: '28%' },
      { left, right: 12, top: '74%', height: '17%' },
    ];
    const xAxes = grids.map((_, i) => ({
      type: 'category' as const, gridIndex: i, data: HOURS.map((h) => String(h)), boundaryGap: true,
      ...ax, splitLine: { show: false },
      axisLabel: { ...ax.axisLabel, show: i === 2, interval: narrow ? 2 : 1 },
      axisLine: { ...ax.axisLine, show: i !== 1 },
    }));
    const prices = [...day.price, ...(day.forecast ?? [])];
    const pMax = Math.max(10, ...prices) * 1.08;
    const yAxes = [
      { type: 'value' as const, gridIndex: 0, min: 0, max: Math.ceil(pMax / 10) * 10, splitNumber: 2, name: 'US$/MWh', nameGap: 8,
        ...ax, nameTextStyle: { ...ax.nameTextStyle, align: 'left' as const, padding: [0, 0, 0, -left + 4] },
        axisLabel: { ...ax.axisLabel, formatter: (v: number) => fmt(v, 0) } },
      { type: 'value' as const, gridIndex: 1, min: -P * 1.05, max: P * 1.05, splitNumber: 2, name: 'MW', nameGap: 8,
        ...ax, nameTextStyle: { ...ax.nameTextStyle, align: 'left' as const, padding: [0, 0, 0, -left + 4] },
        axisLabel: { ...ax.axisLabel, formatter: (v: number) => fmt(v, 0) } },
      { type: 'value' as const, gridIndex: 2, min: 0, max: 1, splitNumber: 1, name: 'Nivel', nameGap: 8,
        ...ax, nameTextStyle: { ...ax.nameTextStyle, align: 'left' as const, padding: [0, 0, 0, -left + 4] },
        axisLabel: { ...ax.axisLabel, formatter: (v: number) => pct(v) } },
    ];
    return {
      animation: !reduced,
      animationDuration: reduced ? 0 : 500,
      animationDurationUpdate: reduced ? 0 : 260,
      animationEasingUpdate: 'cubicOut' as const,
      aria: { enabled: true, label: { description: `Día ${dayLabel(day.date)}: precio, carga y descarga, y nivel de la batería, hora a hora.` } },
      textStyle: { fontFamily: p.sans, color: p.muted },
      axisPointer: { link: [{ xAxisIndex: 'all' }], lineStyle: { color: p.axis } },
      tooltip: {
        ...tooltipBase(p), trigger: 'axis',
        formatter: (ps: { dataIndex: number }[]) => {
          const h = ps[0]?.dataIndex ?? 0;
          return `<div style="font-family:${p.mono};font-size:12px">${hourLabel(h)}</div>`
            + `<div>Precio ${unit(day.price[h], 'US$/MWh')}</div>`
            + (day.forecast ? `<div style="color:${p.muted}">Pronóstico ${unit(day.forecast[h], 'US$/MWh')}</div>` : '')
            + `<div><span style="color:${p.charge}">■</span> Carga ${unit(day.charge[h], 'MW', 1)}</div>`
            + `<div><span style="color:${p.discharge}">■</span> Descarga ${unit(day.discharge[h], 'MW', 1)}</div>`
            + `<div>Nivel ${pct(day.soc[h])}</div>`;
        },
      },
      grid: grids,
      xAxis: xAxes,
      yAxis: yAxes,
      series: series(p),
    };
  }

  function series(p: Pal) {
    const upTo = <T,>(arr: T[]) => arr.map((v, h) => (h <= hour ? v : null));
    const dim = hour < 23;
    const ghost = 0.22;
    const mark = {
      silent: true, symbol: 'none', animation: false,
      lineStyle: { color: p.ink, width: 1, type: 'solid' as const },
      label: { show: false }, data: [{ xAxis: String(hour) }],
    };
    return [
        // Fantasmas: el día completo, atenuado mientras se reproduce.
        { type: 'line', xAxisIndex: 0, yAxisIndex: 0, step: 'middle', data: day.price, showSymbol: false, silent: true,
          lineStyle: { width: 2, color: p.ink, opacity: dim ? ghost : 0 }, z: 1 },
        { type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: day.discharge, stack: 'g', silent: true, barCategoryGap: '22%', barGap: '-100%',
          itemStyle: { color: p.discharge, opacity: dim ? ghost : 0, borderRadius: [3, 3, 0, 0] } },
        { type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: day.charge.map((v) => -v), stack: 'g', silent: true,
          itemStyle: { color: p.charge, opacity: dim ? ghost : 0, borderRadius: [0, 0, 3, 3] } },
        { type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: day.soc, showSymbol: false, silent: true,
          lineStyle: { width: 2, color: p.soc, opacity: dim ? ghost : 0 }, areaStyle: { color: p.soc, opacity: dim ? 0.06 : 0 } },
        // Pronóstico con el que se decidió (discontinuo).
        ...(day.forecast ? [{ name: 'Pronóstico', type: 'line', xAxisIndex: 0, yAxisIndex: 0, step: 'middle', data: day.forecast, showSymbol: false,
          lineStyle: { width: 1.5, type: 'dashed', color: p.muted }, z: 2 }] : []),
        // Lo transcurrido, encima.
        { name: 'Precio', type: 'line', xAxisIndex: 0, yAxisIndex: 0, step: 'middle', data: upTo(day.price), showSymbol: false,
          lineStyle: { width: 2, color: p.ink }, z: 3, markLine: dim ? mark : { data: [] } },
        { name: 'Descarga', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: upTo(day.discharge), stack: 'p', barCategoryGap: '22%', barGap: '-100%',
          itemStyle: { color: p.discharge, borderRadius: [3, 3, 0, 0] }, z: 3, markLine: dim ? mark : { data: [] } },
        { name: 'Carga', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: upTo(day.charge.map((v) => -v)), stack: 'p',
          itemStyle: { color: p.charge, borderRadius: [0, 0, 3, 3] }, z: 3 },
        { name: 'Nivel', type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: upTo(day.soc), showSymbol: false,
          lineStyle: { width: 2, color: p.soc }, areaStyle: { color: p.soc, opacity: 0.16 }, z: 3, markLine: dim ? mark : { data: [] } },
    ];
  }

  function text(h: number): string {
    const c = day.charge[h] ?? 0, d = day.discharge[h] ?? 0;
    const act = d > 0.01 ? `descargando ${unit(d, 'MW', 1)}` : c > 0.01 ? `cargando ${unit(c, 'MW', 1)}` : 'en espera';
    return `${hourLabel(h)} · precio ${unit(day.price[h], 'US$/MWh')} · ${act} · batería ${pct(day.soc[h])}`;
  }

  function account(): void {
    const set = (k: string, v: string) => { const el = root.querySelector(`[data-acc="${k}"]`); if (el) el.textContent = v; };
    set('bought', usd(day.bought_usd));
    set('sold', usd(day.sold_usd));
    set('wear', usd(day.wear_usd));
    set('margin', usd(day.margin_usd));
    set('ceiling', usd(day.ceiling_usd));
    set('capture', day.ceiling_usd > 0 ? pct(day.margin_usd / day.ceiling_usd) : '—');
    set('date', dayLabel(day.date));
    set('battery', `${unit(P, 'MW')} · ${unit(E, 'MWh')}`);
  }

  function panel(h: number): void {
    const c = day.charge[h] ?? 0, d = day.discharge[h] ?? 0, soc = day.soc[h] ?? 0;
    if (now.hour) now.hour.textContent = hourLabel(h);
    if (now.act) {
      const [txt, cls] = d > 0.01 ? [`vende ${unit(d, 'MW', 1)}`, 'border-discharge text-discharge'] : c > 0.01 ? [`compra ${unit(c, 'MW', 1)}`, 'border-charge text-charge'] : ['en espera', 'border-line-strong text-muted'];
      now.act.textContent = txt;
      now.act.className = `num rounded-sm border px-2 py-1 text-sm ${cls}`;
    }
    if (now.price) now.price.textContent = unit(day.price[h], 'US$/MWh');
    if (now.soc) now.soc.textContent = pct(soc);
    if (now.cell) {
      now.cell.style.width = `${Math.max(0, Math.min(1, soc)) * 100}%`;
      now.cell.style.backgroundColor = d > 0.01 ? 'var(--c-discharge)' : c > 0.01 ? 'var(--c-charge)' : 'var(--c-soc)';
    }
  }

  /** full: redibuja todo (cambio de día o de tema); si no, solo funde las series (reproducción fluida). */
  function paint(announce = false, full = true): void {
    if (full) chart.setOption(option(palette()), { notMerge: true });
    else chart.setOption({ series: series(palette()) });
    readout!.textContent = text(hour);
    hourIn!.value = String(hour);
    paintRange(hourIn!);
    panel(hour);
    if (announce && live) live.textContent = text(hour);
  }

  function setDay(d: BessDay, jump?: JumpKey): void {
    stop();
    day = d;
    hour = 23;
    dateIn!.value = d.date;
    jumps.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.jump === jump)));
    if (why) why.textContent = jump ? data.jumps[jump]?.why ?? '' : '';
    account();
    paint(true);
  }

  function stop(): void {
    playing = false;
    if (timer) window.clearInterval(timer);
    timer = undefined;
    playBtn!.setAttribute('aria-pressed', 'false');
    if (playIcon) playIcon.innerHTML = PLAY;
    if (!reduced) playBtn!.querySelector('[data-play-label]')!.textContent = 'Reproducir el día';
  }

  function tick(): void {
    if (hour >= 23) { stop(); paint(true, false); return; }
    hour += 1;
    paint(false, false);
  }

  playBtn.addEventListener('click', () => {
    if (reduced) { hour = hour >= 23 ? 0 : hour + 1; paint(true, false); return; }
    if (playing) { stop(); paint(true, false); return; }
    playing = true;
    playBtn.setAttribute('aria-pressed', 'true');
    playBtn.querySelector('[data-play-label]')!.textContent = 'Pausar';
    if (playIcon) playIcon.innerHTML = PAUSE;
    if (hour >= 23) hour = 0;
    paint(false, false);
    timer = window.setInterval(tick, STEP_MS);
  });
  hourIn.addEventListener('input', () => { stop(); hour = Number(hourIn.value); paint(true, false); });
  dateIn.addEventListener('change', () => {
    const d = byDate.get(dateIn.value);
    if (d) setDay(d);
  });
  jumps.forEach((b) => {
    const key = b.dataset.jump as JumpKey;
    const j = data.jumps[key];
    if (!j || !byDate.has(j.date)) { b.disabled = true; return; }
    b.addEventListener('click', () => setDay(byDate.get(j.date)!, key));
  });
  onTheme(() => paint());

  // Los "días que más costaron" (sección 4) abren aquí.
  window.addEventListener('bess:open-day', (e) => {
    const d = byDate.get((e as CustomEvent<string>).detail);
    if (d) { setDay(d); root.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' }); }
  });

  setDay(day, urlDay ? undefined : data.jumps.typical?.date === day.date ? 'typical' : undefined);
  root.dataset.ready = 'true';

  // El momento de la página: la primera vez que el día se ve entero, se reproduce solo (nunca con movimiento reducido).
  // Cualquier interacción previa lo cancela.
  let touched = false;
  root.addEventListener('pointerdown', () => { touched = true; }, { once: true, capture: true });
  root.addEventListener('keydown', () => { touched = true; }, { once: true, capture: true });
  if (!reduced && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      io.disconnect();
      if (!touched && !playing) playBtn.click();
    }, { threshold: 0.6 });
    io.observe(box);
  }
}
