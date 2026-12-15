import { describe, expect, it } from 'vitest';
import {
  ci, dayLabel, fmt, fmtInt, fmtSigned, hourLabel, longDate, pct, pp, shortCommit, shortDay, unit, usd, usdCompact, years,
} from './format';

const S = ' ';

describe('fmt', () => {
  it('usa coma decimal y punto de miles', () => {
    expect(fmt(1234.56, 2)).toBe('1.234,56');
    expect(fmt(12345.5, 1)).toBe('12.345,5');
    expect(fmt(0.5, 3)).toBe('0,500');
  });
  it('usa el menos tipográfico y nunca escribe −0', () => {
    expect(fmt(-2.5, 1)).toBe('−2,5');
    expect(fmt(-0.00001, 2)).toBe('0,00');
  });
  it('devuelve una raya para lo que no es número', () => {
    expect(fmt(null)).toBe('—');
    expect(fmt(undefined)).toBe('—');
    expect(fmt(Number.NaN)).toBe('—');
    expect(fmt(Number.POSITIVE_INFINITY)).toBe('—');
  });
});

describe('fmtSigned y fmtInt', () => {
  it('pone + solo a lo positivo distinto de cero', () => {
    expect(fmtSigned(1.25, 1)).toBe('+1,3');
    expect(fmtSigned(-1.25, 1)).toBe('−1,3');
    expect(fmtSigned(0.001, 1)).toBe('0,0');
  });
  it('redondea enteros con miles', () => {
    expect(fmtInt(12345.6)).toBe('12.346');
    expect(fmtInt(null)).toBe('—');
  });
});

describe('porcentajes e intervalos', () => {
  it('pct', () => {
    expect(pct(0.482)).toBe(`48${S}%`);
    expect(pct(0.4825, 1)).toBe(`48,3${S}%`);
    expect(pct(null)).toBe('—');
  });
  it('pp', () => {
    expect(pp(0.031)).toBe(`+3,1${S}pp`);
    expect(pp(-0.031)).toBe(`−3,1${S}pp`);
  });
  it('ci entre corchetes con punto y coma', () => {
    expect(ci(-0.2, 1.4)).toBe('[−0,2; +1,4]');
    expect(ci(0.2, 1.4, 1, false)).toBe('[0,2; 1,4]');
    expect(ci(null, 1)).toBe('');
  });
});

describe('unidades', () => {
  it('unit', () => {
    expect(unit(9, 'MW')).toBe(`9${S}MW`);
    expect(unit(36.5, 'MWh', 1)).toBe(`36,5${S}MWh`);
    expect(unit(null, 'MW')).toBe('—');
  });
  it('usd', () => {
    expect(usd(12345.6)).toBe(`US$${S}12.346`);
    expect(usd(-500)).toBe(`−US$${S}500`);
    expect(usd(500, 0, true)).toBe(`+US$${S}500`);
    expect(usd(Number.NaN)).toBe('—');
  });
  it('usdCompact', () => {
    expect(usdCompact(1_250_000)).toBe(`US$${S}1,25${S}M`);
    expect(usdCompact(48_300)).toBe(`US$${S}48,3${S}mil`);
    expect(usdCompact(950)).toBe(`US$${S}950`);
    expect(usdCompact(-2_000_000)).toBe(`−US$${S}2,00${S}M`);
  });
  it('years en singular y plural', () => {
    expect(years(7.25)).toBe(`7,3${S}años`);
    expect(years(1)).toBe(`1,0${S}año`);
    expect(years(null)).toBe('—');
  });
  it('hourLabel', () => {
    expect(hourLabel(0)).toBe('00:00');
    expect(hourLabel(14)).toBe('14:00');
    expect(hourLabel(24)).toBe('00:00');
  });
});

describe('fechas en hora de Chile', () => {
  it('longDate, dayLabel y shortDay', () => {
    expect(longDate('2026-12-13')).toBe('13 de diciembre de 2026');
    expect(dayLabel('2026-12-13')).toBe('dom 13 dic 2026');
    expect(shortDay('2026-12-13')).toBe('13 dic');
    expect(longDate('no-es-fecha')).toBe('—');
  });
  it('shortCommit', () => {
    expect(shortCommit('0123456789abcdef')).toBe('0123456');
    expect(shortCommit(null)).toBe('');
  });
});
