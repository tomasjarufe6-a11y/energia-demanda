// Definiciones cortas para los "?" (components/Term.astro).
export interface Term { id: string; term: string; short: string }

export const GLOSSARY: Term[] = [
  { id: 'cmg', term: 'Costo marginal (CMg)',
    short: 'Lo que cuesta producir un MWh más en una barra del sistema, hora a hora. Es el precio al que una batería chica compra y vende su energía.' },
  { id: 'techo', term: 'Techo',
    short: 'Lo que habría ganado la batería si hubiera conocido todos los precios de antemano. Nadie lo alcanza: sirve de vara.' },
  { id: 'captura', term: '% del techo',
    short: 'Margen de una estrategia dividido por el margen del techo, en el mismo período. Es la métrica del rubro (capture rate).' },
  { id: 'compuerta', term: 'Compuerta',
    short: 'Las 08:00 del día anterior: la decisión se toma con lo que se sabe a esa hora y nada después.' },
  { id: 'soc', term: 'Nivel de carga',
    short: 'Cuánta energía tiene la batería, como % de su energía útil (SoC, state of charge).' },
  { id: 'eficiencia', term: 'Eficiencia ida y vuelta',
    short: 'De cada MWh que entra, cuánto vuelve a salir. Con 85 % se pierden 15 de cada 100.' },
  { id: 'desgaste', term: 'Desgaste',
    short: 'Un costo por cada MWh descargado que representa el envejecimiento de las celdas. Evita ciclos que casi no dejan margen.' },
  { id: 'walk-forward', term: 'Walk-forward',
    short: 'Cada decisión usa solo datos anteriores a ella: avanzo día a día como si estuviera en vivo.' },
];

export function term(id: string): Term {
  const t = GLOSSARY.find((g) => g.id === id);
  if (!t) throw new Error(`Término desconocido en el glosario: ${id}`);
  return t;
}
