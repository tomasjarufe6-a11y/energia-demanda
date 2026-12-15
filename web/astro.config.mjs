// @ts-check
import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

// GitHub Pages sirve el sitio en /energia-demanda/. Para un dominio propio
// (p. ej. tomasjarufe.site) basta con SITE_URL=https://tomasjarufe.site y BASE_PATH=/
const site = process.env.SITE_URL ?? 'https://tomasjarufe6-a11y.github.io';
const rawBase = process.env.BASE_PATH ?? '/energia-demanda/';
const base = rawBase.endsWith('/') ? rawBase : `${rawBase}/`;

export default defineConfig({
  site,
  base,
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  vite: {
    plugins: [tailwindcss()],
    worker: { format: 'es' },
    build: { chunkSizeWarningLimit: 700 },
  },
});
