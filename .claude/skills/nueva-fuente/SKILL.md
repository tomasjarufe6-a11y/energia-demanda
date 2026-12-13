---
name: nueva-fuente
description: Pasos para agregar una fuente de datos nueva (módulo de ingesta, caché, test de esquema, fila en docs/fuentes.md).
argument-hint: [nombre]
---
Para agregar $ARGUMENTS:
1. Lee los términos de uso de la fuente y anótalos (URL, fecha, cita textual).
2. Crea `src/energia/ingest/<fuente>.py`; descarga con `energia.ingest.http.fetch` (caché, pausa
   ≥ 2 s, reintentos, `.meta.json` con `descargado_el`). Crudo en `data/raw/<fuente>/`, nunca editado.
3. Normaliza a `data/interim/` en UTC con hora local derivada y `disponible_desde`.
4. Test de esquema en `tests/` (columnas, tipos, rangos) que se salta si no hay datos.
5. Fila en `docs/fuentes.md`: URL, cobertura, histórico, retraso de publicación, términos.
6. Target en el `Makefile` y nota en la bitácora.
