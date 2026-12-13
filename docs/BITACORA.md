# Bitácora — energia-demanda

## Estado actual
- Fase: **B0/B1**. Investigación cerrada (`docs/investigacion/SINTESIS.md`); PLAN en v4.0.
- Clave del Coordinador: activa (env var local + secret de GitHub). Probada con `generacion-real/v3`.
- Particiones del esquema A fijadas en `src/energia/split.py` antes de descargar demanda.
- Pendiente de Tomás: enviar `docs/solicitud_cen.md` al Coordinador.

## Registro

### 2026-12-13 — Síntesis de la investigación y PLAN v4.0
- Llegaron los 11 informes y la revisión independiente (`REVISION.md`, "acepta con reservas").
- Escribí `SINTESIS.md` con 16 decisiones. Las que más pesan: dos series de demanda por el quiebre
  de baterías del 7-10-2025; la serie oficial definitiva decide (la reconstrucción desde la
  generación solo opera, tras G-recon); clima solo Single Runs ECMWF 00z; particiones nuevas
  (prueba final 2025-12-01 → 2026-11-30); criterios de éxito corregidos (D7); comparación final
  contra modelos existentes (D14).
- **Corrección de criterios declarada:** Oro baja de "MAE 10 % menor con DM" a "IC del skill > 0 y
  skill puntual ≥ 5 %" (más fácil; a cambio, tipo I acotado y sin lecturas elegidas después). El
  10 % queda como mención "Oro 10". Plata deja de ser "MAPE ≤ oficial" (moneda al aire) y pasa a
  no inferioridad con margen 7,5 % más intervalos honestos.
- Corregí el PLAN (B.0.1, v4.0) y fijé `pandas<3` y `scipy<1.17`.
- Términos del Coordinador: borrador de solicitud en `docs/solicitud_cen.md`; mientras tanto, los
  límites de SINTESIS D2.

### 2026-12-13 — Arranque
- Creé el repo con agentes, skills, plantilla de fichas y CLAUDE.md adaptados desde fútbol.
- Lancé la ola de investigación: 9 temas de la guía (API, pronóstico oficial, estado del arte,
  clima, particularidades del SEN, evaluación, herramientas, competidores, presentación) más 2
  inventarios de modelos existentes (académicos/abiertos y operadores/comerciales) con "qué le
  falta a cada uno", para la comparación final que pidió Tomás.
- Autorizaciones de Tomás: prueba final sin consulta si auditor y revisor aprueban; encender
  workflows y publicar web; repos `energia-demanda` (público) + `energia-datos` (privado); GitHub Pages.
