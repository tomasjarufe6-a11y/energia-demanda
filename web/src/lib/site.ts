export const FUTBOL_URL = 'https://tomasjarufe6-a11y.github.io/futbol-prediccion/';
export const AUTHOR = 'Tomás Jarufe';
export const EMAIL = 'tjarufe@usm.cl';
export const REPO_URL = 'https://github.com/tomasjarufe6-a11y/energia-demanda';
/** Planes sellados de baterías: un JSON por día, escrito por el workflow bess-plan antes de la compuerta. */
export const PREDICTIONS_URL = `${REPO_URL}/tree/main/predictions/bess`;

/** Une la base configurada (BASE_PATH) con una ruta interna. */
export function href(path = ''): string {
  const base = import.meta.env.BASE_URL.replace(/\/+$/, '');
  const clean = path.replace(/^\/+/, '');
  return clean ? `${base}/${clean}` : `${base}/`;
}

export interface NavItem { slug: string; label: string; blurb: string }

/** Las tres partes del portafolio, en el orden de la portada, más la página del método. */
export const NAV: NavItem[] = [
  { slug: 'baterias', label: 'Baterías', blurb: 'Cuándo cargar y descargar una batería con los costos marginales del SEN.' },
  { slug: 'demanda', label: 'Demanda', blurb: 'Pronóstico de la demanda eléctrica de Chile contra el oficial.' },
  { slug: 'futbol', label: 'Fútbol', blurb: 'Un ensayo para aprender a medir un modelo contra el mercado.' },
  { slug: 'metodo', label: 'Método', blurb: 'Cómo mido sin engañarme: compuerta, walk-forward, registro sellado y auditorías.' },
];
