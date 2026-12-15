// Definiciones cortas para los "?" (components/Term.astro).
export interface Term { id: string; term: string; short: string }

export const GLOSSARY: Term[] = [
  { id: 'cmg', term: 'Costo marginal (CMg)',
    short: 'Lo que cuesta producir un MWh más en una barra del sistema, hora a hora. Es el precio al que una batería chica compra y vende su energía.' },
  { id: 'techo', term: 'Techo',
    short: 'El margen del arbitraje de energía con información perfecta, en este modelo: lo que habría obtenido la batería conociendo todos los precios de antemano. Nadie lo alcanza: sirve de vara.' },
  { id: 'captura', term: '% del techo (captura)',
    short: 'Margen de una estrategia sumado en el período, dividido por el margen del techo sumado en el mismo período (razón de sumas, no promedio de días). Es la métrica del rubro (capture rate).' },
  { id: 'regret', term: 'Regret',
    short: 'Margen del techo menos el de la estrategia, sumado en el período. Es lo que cuesta decidir sin conocer el futuro.' },
  { id: 'compuerta', term: 'Compuerta',
    short: 'Las 08:00 del día anterior: la decisión se toma con lo que se sabe a esa hora y nada después. Es la hora a la que las baterías informan su programa del día siguiente (NT de Programación, art. 2-118).' },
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
