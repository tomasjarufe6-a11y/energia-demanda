# Reporte de calidad del CMg horario (Proyecto C)

Generado por `energia.bess.data_report` sobre `data/interim/bess/cmg_hourly.parquet`. Fuente: Coordinador Eléctrico Nacional.


Filas: **192**; barras: **8** de 8; desde 2026-12-14 00:00 hasta 2026-12-14 23:00 (hora local); por fuente: {'v4_online': 192}.

## Alertas abiertas


Ninguna.

## 1. Integridad (todo el período)

| barra | horas | primera (local) | última (local) | huecos [h] | mínimo ≥ 0 | horas < 4 cuartos |
|---|---|---|---|---|---|---|
| TARAPACA______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| CRUCERO_______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| ATACAMA_______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| CARDONES______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| P.AZUCAR______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| QUILLOTA______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| CHARRUA_______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |
| P.MONTT_______220 | 24 | 2026-12-14 00:00 | 2026-12-14 23:00 | 0 | sí | 0 |


Duplicados (barra, ts_utc): **0**. Mínimo global ≥ 0: **sí**.


### Días de cambio de hora y días incompletos


No hay días de 23/25 h en el período cubierto.


Todos los (barra, día) interiores tienen las horas esperadas (23, 24 o 25).

## 2. Estadísticas de precios (solo días de desarrollo)


De 2025-01-01 en adelante este reporte es **solo integridad**: 192 horas quedan fuera de las estadísticas de precios hasta que se abra la prueba final (bloqueante B4).


_No hay datos de desarrollo (≤ 2024-12-31) todavía: faltan las exportaciones web._
