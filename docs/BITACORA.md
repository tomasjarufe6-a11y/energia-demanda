# Bitácora — energia-demanda

## Estado actual
- Fase: **B0/B1**. Investigación cerrada (`docs/investigacion/SINTESIS.md`); PLAN en v4.0.
- Clave del Coordinador: activa (env var local + secret de GitHub). Probada con `generacion-real/v3`.
- Particiones del esquema A fijadas en `src/energia/split.py` antes de descargar demanda.
- Pendiente de Tomás: enviar `docs/solicitud_cen.md` al Coordinador.

## Registro

### 2026-12-13 (noche) — Calibración contra la demanda oficial (Qlik, jul–sep 2026)
- Tomás exportó a mano la demanda sistémica real oficial del 01-07 al 30-09-2026 (lo único que la app
  ofrece; revisé con Chrome que no deja elegir fechas anteriores).
- **La exportación de la app viene en hora fija UTC−4 todo el año** (sin cambio de hora): después del
  06-09-2026 calza desplazada una hora. Verificado con el centroide solar de `generacion-real`, que no
  salta (nuestra conversión a UTC es la correcta).
- Reconstrucción (generación por central, sin carga de baterías, descuento por tecnología ajustado en
  jul–ago): en septiembre (fuera del ajuste) MAE horario 0,95 %, sesgo −0,28 %, peor sesgo por hora
  1,3 %. **No cumple G-recon** (≤ 0,30 % y ≤ 0,10 %): la definición oficial resta flujos en
  subestaciones que no se publican. Según D4, la reconstrucción solo opera; el dato que decide es la
  serie oficial, hoy disponible solo para jul–sep 2026 (dentro de la prueba final).
- El pronóstico oficial (v4) tiene historia desde el 2023-10-01; ya están los meses de control.
- `demanda-neta` vs suma de `generacion-real`: difieren ~2 % en jul–sep 2026 (por investigar:
  versiones provisorias vs finales).

### 2026-12-13 (tarde) — Baterías resueltas en los datos; ritmo de descarga
- **Hallazgo:** en `generacion-real`, la carga de baterías viene como filas BESS "Retiro" con signo
  positivo, y `gen_bruta_mwh` de `demanda-neta` es la suma de todo (incluye esa carga). Generación
  total − Retiro a las 13 h del 10-06-2026 = 14.158, igual al récord oficial informado (14.157,5).
  Así: demanda con SAE = generación sin Retiro; demanda sin SAE = la anterior − carga de baterías.
  El máximo de invierno de `gen_bruta` pasó de las 19 h (2022–2024) al mediodía (2025–2026).
- El XLSX público de generación horaria del CEN solo trae el total (sin baterías): no basta.
- Tomás descargó a mano de la app Qlik la demanda sistémica real oficial del 24 al 30-09-2026 (167 h),
  para validar la reconstrucción (G-recon).
- **Decisión de Tomás:** bajar `generacion-real` y el pronóstico a ritmo rápido (≈ una llamada cada
  4 s) en vez del límite documentado de 60/h, asumiendo el riesgo frente a los términos del CEN
  (que prohíben la extracción masiva sin autorización). Sigue pendiente enviar la solicitud al CEN.
- Agregué `openpyxl`.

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
