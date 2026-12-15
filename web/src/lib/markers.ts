// Marcadores de C7: el texto (del LLM o de la plantilla) nunca trae cifras propias. Escribe {{margen_anual}},
// {{captura}}, etc., y el navegador los rellena con lo que muestra el simulador. Reglas:
//   - un marcador conocido sin valor se muestra como "—";
//   - un marcador desconocido nunca se muestra crudo: también "—";
//   - un texto del LLM con dígitos fuera de los marcadores se descarta y se usa la plantilla
//     (así una cifra inventada no puede llegar a la página).

export const MARKERS = {
  margen_anual: 'margen de mi estrategia al año, con la potencia elegida',
  margen_mw: 'margen por MW al año',
  techo_mw: 'techo (información perfecta) por MW al año',
  captura: '% del techo capturado',
  ciclos: 'ciclos equivalentes al año',
  energia: 'energía útil de la batería',
  recuperacion: 'años para recuperar la inversión si el período se repitiera',
  potencia: 'potencia elegida',
  duracion: 'duración elegida',
  eficiencia: 'eficiencia elegida',
  desgaste: 'desgaste elegido',
  barra: 'nombre de la barra',
  periodo: 'nombre del período',
  inversion: 'inversión por kWh',
} as const;
export type Marker = keyof typeof MARKERS;
export type MarkerValues = Partial<Record<Marker, string | null>>;

const MISSING = '—';
const MARKER_RE = /\{\{\s*([^{}]*?)\s*\}\}/g;

export function isMarker(k: string): k is Marker { return Object.prototype.hasOwnProperty.call(MARKERS, k); }

/** Reemplaza cada {{marcador}}. Desconocidos y vacíos → "—"; restos de llaves sueltas se borran. */
export function fillMarkers(text: string, values: MarkerValues): string {
  return text
    .replace(MARKER_RE, (_m, k: string) => {
      if (!isMarker(k)) return MISSING;
      const v = values[k];
      return v == null || v.trim() === '' ? MISSING : v;
    })
    .replace(/\{\{|\}\}/g, '');
}

/** Marcadores que usa un texto (conocidos o no). */
export function markersIn(text: string): string[] {
  return [...text.matchAll(MARKER_RE)].map((m) => m[1] ?? '');
}

/** ¿Hay algún dígito fuera de los marcadores? Si lo hay, el texto trae una cifra que no viene del optimizador. */
export function hasOwnDigits(text: string): boolean {
  return /\d/.test(text.replace(MARKER_RE, ''));
}

/** Plantilla sin LLM (también es el respaldo si el texto del LLM no es seguro). */
export const TEMPLATE =
  'Con una batería de {{potencia}} y {{duracion}} ({{energia}}), {{eficiencia}} de eficiencia y {{desgaste}} de desgaste, '
  + 'en {{barra}} durante {{periodo}}, el margen de mi estrategia sería {{margen_anual}} al año ({{margen_mw}} por MW), '
  + 'el {{captura}} del techo de {{techo_mw}} por MW. Serían {{ciclos}} ciclos al año.';

/** Texto final: el del LLM si es seguro (sin cifras propias y con algún marcador), si no la plantilla. */
export function explanation(llmText: string | null | undefined, values: MarkerValues): { text: string; source: 'llm' | 'plantilla' } {
  const t = (llmText ?? '').trim();
  if (t && !hasOwnDigits(t) && markersIn(t).length > 0) return { text: fillMarkers(t, values), source: 'llm' };
  return { text: fillMarkers(TEMPLATE, values), source: 'plantilla' };
}
