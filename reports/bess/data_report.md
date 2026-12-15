# Reporte de calidad del CMg horario (Proyecto C)

Generado por `energia.bess.data_report` sobre `data/interim/bess/cmg_hourly.parquet`. Fuente: Coordinador Eléctrico Nacional.


Filas: **173528**; barras: **8** de 8; desde 2024-06-17 00:00 hasta 2026-12-14 23:00 (hora local); por fuente: {'v2': 5376, 'v4_online': 192, 'web': 167960}.


Cobertura por fuente (después de la prioridad web > v4 real > v2 > v4 en línea > CNE; hora local):

| fuente | horas | barras | primera | ultima |
|---|---|---|---|---|
| v2 | 5376 | 8 | 2024-06-17 00:00 | 2024-07-14 23:00 |
| v4_online | 192 | 8 | 2026-12-14 00:00 | 2026-12-14 23:00 |
| web | 167960 | 8 | 2024-07-15 00:00 | 2026-12-06 23:00 |

## Alertas abiertas


- TARAPACA______220: 172 horas faltantes
- CRUCERO_______220: 172 horas faltantes
- ATACAMA_______220: 172 horas faltantes
- CARDONES______220: 172 horas faltantes
- P.AZUCAR______220: 172 horas faltantes
- QUILLOTA______220: 172 horas faltantes
- CHARRUA_______220: 172 horas faltantes
- P.MONTT_______220: 172 horas faltantes
- 32 (barra, día) con horas ≠ esperadas

## 1. Integridad (todo el período)

| barra | horas | primera (local) | última (local) | huecos [h] | mínimo ≥ 0 | horas < 4 cuartos |
|---|---|---|---|---|---|---|
| TARAPACA______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| CRUCERO_______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| ATACAMA_______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| CARDONES______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| P.AZUCAR______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| QUILLOTA______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| CHARRUA_______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |
| P.MONTT_______220 | 21691 | 2024-06-17 00:00 | 2026-12-14 23:00 | 172 | sí | 0 |


Duplicados (barra, ts_utc): **0**. Mínimo global ≥ 0: **sí**.


Huecos (hora local de inicio → fin):

- TARAPACA______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- TARAPACA______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- TARAPACA______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- TARAPACA______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- TARAPACA______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- CRUCERO_______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- CRUCERO_______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- CRUCERO_______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- CRUCERO_______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- CRUCERO_______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- ATACAMA_______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- ATACAMA_______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- ATACAMA_______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- ATACAMA_______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- ATACAMA_______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- CARDONES______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- CARDONES______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- CARDONES______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- CARDONES______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- CARDONES______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- P.AZUCAR______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- P.AZUCAR______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- P.AZUCAR______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- P.AZUCAR______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- P.AZUCAR______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- QUILLOTA______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- QUILLOTA______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- QUILLOTA______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- QUILLOTA______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- QUILLOTA______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- CHARRUA_______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- CHARRUA_______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- CHARRUA_______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- CHARRUA_______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- CHARRUA_______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)
- P.MONTT_______220: 2025-04-05 23:00 → 2025-04-05 23:00 (1 h)
- P.MONTT_______220: 2026-04-04 23:00 → 2026-04-04 23:00 (1 h)
- P.MONTT_______220: 2026-10-30 05:00 → 2026-10-30 05:00 (1 h)
- P.MONTT_______220: 2026-10-31 23:00 → 2026-10-31 23:00 (1 h)
- P.MONTT_______220: 2026-12-07 00:00 → 2026-12-13 23:00 (168 h)


### Días de cambio de hora y días incompletos


| dia | esperadas | min_barra | max_barra |
|---|---|---|---|
| 2024-09-08 | 23 | 23 | 23 |
| 2025-04-05 | 25 | 24 | 24 |
| 2025-09-07 | 23 | 23 | 23 |
| 2026-04-04 | 25 | 24 | 24 |
| 2026-09-06 | 23 | 23 | 23 |


(barra, día) con horas distintas de las esperadas (primeros 20):

| barra | dia | horas | esperadas |
|---|---|---|---|
| ATACAMA_______220 | 2025-04-05 | 24 | 25 |
| ATACAMA_______220 | 2026-04-04 | 24 | 25 |
| ATACAMA_______220 | 2026-10-30 | 23 | 24 |
| ATACAMA_______220 | 2026-10-31 | 23 | 24 |
| CARDONES______220 | 2025-04-05 | 24 | 25 |
| CARDONES______220 | 2026-04-04 | 24 | 25 |
| CARDONES______220 | 2026-10-30 | 23 | 24 |
| CARDONES______220 | 2026-10-31 | 23 | 24 |
| CHARRUA_______220 | 2025-04-05 | 24 | 25 |
| CHARRUA_______220 | 2026-04-04 | 24 | 25 |
| CHARRUA_______220 | 2026-10-30 | 23 | 24 |
| CHARRUA_______220 | 2026-10-31 | 23 | 24 |
| CRUCERO_______220 | 2025-04-05 | 24 | 25 |
| CRUCERO_______220 | 2026-04-04 | 24 | 25 |
| CRUCERO_______220 | 2026-10-30 | 23 | 24 |
| CRUCERO_______220 | 2026-10-31 | 23 | 24 |
| P.AZUCAR______220 | 2025-04-05 | 24 | 25 |
| P.AZUCAR______220 | 2026-04-04 | 24 | 25 |
| P.AZUCAR______220 | 2026-10-30 | 23 | 24 |
| P.AZUCAR______220 | 2026-10-31 | 23 | 24 |

## 2. Estadísticas de precios (solo días de desarrollo)


De 2025-01-01 en adelante este reporte es **solo integridad**: 135520 horas quedan fuera de las estadísticas de precios hasta que se abra la prueba final (bloqueante B4).


### % de horas con CMg ≤ 1 USD/MWh, por barra y año

| barra | 2024 |
|---|---|
| TARAPACA______220 | 38.9 |
| CRUCERO_______220 | 38.2 |
| ATACAMA_______220 | 38.2 |
| CARDONES______220 | 38.3 |
| P.AZUCAR______220 | 38.1 |
| QUILLOTA______220 | 34.0 |
| CHARRUA_______220 | 37.1 |
| P.MONTT_______220 | 29.8 |


### Desacople: % de horas con máx − mín entre barras > 5 USD/MWh

| anio | horas | pct_desacople | spread_medio |
|---|---|---|---|
| 2024 | 4751 | 79.2 | 41.8 |


### |CMg barra − CMg Quillota| medio [USD/MWh], por año

| barra | 2024 |
|---|---|
| ATACAMA_______220 | 8.6 |
| CARDONES______220 | 5.4 |
| CHARRUA_______220 | 5.9 |
| CRUCERO_______220 | 8.5 |
| P.AZUCAR______220 | 4.0 |
| P.MONTT_______220 | 29.8 |
| TARAPACA______220 | 11.8 |
