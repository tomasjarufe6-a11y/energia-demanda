// Lectura de los JSON de baterías AL CONSTRUIR (el sitio se reconstruye cuando cambian).
// Si un archivo falta o no cumple el contrato, la sección muestra un estado vacío; el build no falla.
// Los archivos grandes (días, grilla, precios) se cargan en el navegador desde la misma carpeta.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { hasMeta, type BessCumulative, type BessIndex, type BessQuestions, type BessRegistry, type Meta } from './bess-contracts';

const DIR = process.env.BESS_DATA_DIR ?? join(process.cwd(), 'public', 'data', 'bess');

export interface Loaded<T> { data: T | null; reason: string | null; file: string }

function load<T>(file: string, check: (x: unknown) => boolean = hasMeta): Loaded<T> {
  try {
    const raw: unknown = JSON.parse(readFileSync(join(DIR, file), 'utf8'));
    if (!check(raw)) return { data: null, reason: 'no cumple el contrato', file };
    return { data: raw as T, reason: null, file };
  } catch (e) {
    const code = (e as NodeJS.ErrnoException).code;
    return { data: null, reason: code === 'ENOENT' ? 'todavía no existe' : 'no es JSON válido', file };
  }
}

export function loadBess() {
  const index = load<BessIndex>('index.json', (x) => hasMeta(x) && Array.isArray((x as BessIndex).buses));
  const cumulative = load<BessCumulative>('cumulative.json', (x) => hasMeta(x) && Array.isArray((x as BessCumulative).dates));
  const questions = load<BessQuestions>('questions.json', (x) => hasMeta(x) && Array.isArray((x as BessQuestions).questions));
  const registry = load<BessRegistry>('registry.json', (x) => hasMeta(x) && Array.isArray((x as BessRegistry).entries));
  const all: Loaded<{ meta: Meta }>[] = [index, cumulative, questions, registry];
  const synthetic = all.filter((l) => l.data?.meta.synthetic).map((l) => l.file);
  return { index, cumulative, questions, registry, synthetic };
}
