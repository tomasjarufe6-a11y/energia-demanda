# 02 — Cómo operan de verdad las baterías del SEN y qué datos hay para compararse

Subagente `investigador`, 2026-12-15. Proyecto C (optimizador de baterías: PL horaria, Pyomo + HiGHS, una barra, solo arbitraje contra CMg real).

Estados: **verificado** = lo leí en la fuente primaria o lo medí en los datos del repo; **no verificado** = viene de prensa o de fuente secundaria, o no pude leer el dato exacto; **contradice el plan** = choca con un supuesto del Proyecto C.

Todas las consultas web se hicieron el 2026-12-15. Los análisis de datos son solo de lectura, sobre `data/raw/coordinador/generacion-real/` (JSON crudos por día y página). El script de extracción quedó fuera del repo, en el scratchpad de la sesión.

---

## Resumen

1. **Hoy una batería grande del SEN no decide su propio despacho.** El Coordinador (CEN) la programa. Con el DS 125 vigente para almacenamiento, el titular propone un programa de **retiros** (carga) y el CEN lo recorta si no es "eficiente". La **inyección** (descarga) la decide el CEN, con un costo variable derivado del CMg pagado al cargar. Con el DS 32/2025 (publicado el 17-06-2026), el CEN fija **centralizadamente los horarios de carga y descarga** con un costo de oportunidad. Solo los sistemas de **hasta 9 MW** pueden pedir autodespacho. Tiene 24 meses para implementarlo; mientras tanto rige el DS 125. → **Contradice el plan** si el proyecto se presenta como "cómo operaría una batería": eso solo es literal para una batería de ≤ 9 MW en autodespacho.
2. **La energía se liquida al CMg de la barra** (DS 125 art. 94), así que el margen "Σ CMg·descarga − Σ CMg·carga" sí es la remuneración de energía. A eso se suman la potencia de suficiencia (DS 70/2023) y, eventualmente, los SSCC. → El proyecto es honesto como **"valor del arbitraje de energía (techo) y cuánto de ese valor captura cada estrategia"**, no como un despachador real.
3. **Los datos del repo alcanzan para comparar con baterías reales.** `generacion-real` trae, por central y por hora, la inyección y el retiro de **~70 instalaciones BESS/SAE**. Desde 2025-08 el retiro viene separado en "de central" (carga desde la planta FV propia) y "del sistema" (carga desde la red). Faltan la **barra** de cada BESS, su **MWh** y el **CMg** horario por barra en el repo: el CMg está en `costo-marginal-real/v4` (desde 2025-10-15), pero aún no se ha descargado.
4. **La flota real ya opera como la "regla simple".** En 2026-09, ~98 % de la carga ocurre entre las 08 y las 17 h y ~97 % de la descarga entre las 17 y las 08 h. La descarga equivale a 3–5 horas a potencia máxima por día (≈ 1 ciclo/día).
5. **Canibalización observable.** La descarga de las baterías entra al cálculo del CMg como demanda negativa. Vinken midió un CMg real de ~3 USD/MWh entre las 19 y las 23 h de un día de octubre de 2026, contra ~41 en una simulación optimizada (no verificado: prensa). Un PL que usa el CMg histórico como precio exógeno ya incorpora el efecto de las ~6 GW de baterías existentes. → Hay que decirlo en el informe.

---

## 1. Marco regulatorio

### 1.1 Ley 21.505 (21-11-2022) — **verificado**

Leí el texto en el Diario Oficial: Ley N° 21.505, "Promueve el almacenamiento de energía eléctrica y la electromovilidad", Diario Oficial N° 43.406, 21-11-2022, CVE 2220184 (<https://www.diariooficial.interior.gob.cl/publicaciones/2022/11/21/43406/01/2220184.pdf>).

- Agrega "sistemas de almacenamiento" a los coordinados (art. 72°-2) y a la coordinación y operación (arts. 72°-17 y 72°-18 LGSE). También los agrega a la remuneración de inyecciones y excedentes de potencia (art. 149) y a la generación distribuida (149 bis y ter, incluidos vehículos eléctricos), y crea los "Sistemas generación-consumo" (art. 225 af).
- No fija por sí misma cómo se despacha ni cómo se paga la batería: lo remite a reglamento (art. 1° transitorio, plazo de 1 año).
- Según Garrigues, la ley "incorporó explícitamente los sistemas de almacenamiento, incluidos los *stand-alone*, al mercado de capacidad" (<https://www.garrigues.com/es_ES/noticia/chile-aprueban-cambios-relevantes-reconocimiento-compensacion-sistemas-almacenamiento>, 04-06-2024). **No verificado** en el texto: lo hace por la vía del art. 149.

### 1.2 DS 125/2017, Reglamento de Coordinación y Operación (texto original) — **verificado**

Leí el texto en el Diario Oficial N° 42.533, 20-12-2019, CVE 1699784, Título "Del almacenamiento de energía", arts. 90–114 (<https://www.diariooficial.interior.gob.cl/publicaciones/2019/12/20/42533/01/1699784.pdf>).

- **Usos (art. 90):** SSCC, infraestructura de transmisión o "arbitraje de precios de energía".
- **Despacho (art. 91):** "las inyecciones de estas instalaciones serán determinadas por el Coordinador".
- **Modos (art. 92):** "Modo Retiro" y "Modo Inyección" por el mismo punto de conexión, nunca simultáneos.
- **Liquidación (art. 94):** las inyecciones y retiros "destinados al arbitraje de precios de energía, deberán ser asignados [...] al costo marginal de las respectivas barras de inyección y retiro".
- **Cargos (art. 97):** los retiros para almacenamiento no pagan cargos de cliente final (transmisión, cuota ERNC, SSCC, etc.).
- **Programa de carga (arts. 98–102):** el titular informa un programa horario de retiros. El CEN calcula un "programa eficiente" de inyecciones y retiros que minimiza el costo total. Las horas en que el titular quiere cargar más que lo eficiente se califican como "horas que no contribuyen a la operación económica y segura". El titular entrega un programa definitivo y el CEN vigila la operación real contra el programa eficiente.
- **Descarga (arts. 103–106):** el CEN elige una de dos vías. (a) Pone la batería en la lista de prioridad de colocación con un **costo variable** = CMg pagado al cargar durante la "ventana de valorización", dividido por la eficiencia. (b) Optimiza la colocación de la energía almacenada con un valor no inferior a ese costo variable.
- **Centrales renovables con almacenamiento (arts. 110–112):** son centrales FV + BESS, con modos carga, descarga y generación directa. El CEN las programa por costo declarado o por optimización.

### 1.3 DS 32/2025, que modifica el DS 125 (Diario Oficial 17-06-2026) — **verificado**

Leí el texto en el Diario Oficial N° 44.477, 17-06-2026, CVE 2825797 (copia en <https://energia.gob.cl/sites/default/files/dec_32_2025publicado.pdf>).

- **Nuevas definiciones:** "Costo de Oportunidad" = "costo de la energía gestionable, que es calculado y utilizado por el Coordinador para minimizar el costo presente y el costo futuro esperado de operación y falla" (lit. w). El "Costo de Producción" de un SAE es su costo de oportunidad (art. 37 nuevo).
- **Art. 103 nuevo:** el CEN "determinará centralizadamente los horarios de carga y descarga de la instalación". El costo de oportunidad no puede ser inferior al costo variable del art. 105.
- **Autodespacho (art. 103 inc. 2):** solo para SAE y bombeo "con capacidad de inyección de hasta 9 megawatts", con autorización del CEN. Deben informar "diariamente un programa de retiros e inyecciones destinadas al arbitraje de energía".
- **Saldos (art. 100 nuevo):** los saldos de inyecciones y retiros valorizados "serán de cargo del Coordinado respectivo", es decir, la batería se lleva el margen de energía al CMg.
- **Comercialización (art. 93 inc. 2 nuevo):** si un SAE retira para vender a distribuidoras o clientes libres, paga todos los cargos de cliente final.
- **Centrales renovables con almacenamiento (art. 112 nuevo):** se programan como una sola central o separadas en generación (costo variable) y almacenamiento (como SAE). Si el titular no elige, se aplica la opción separada (art. 7° transitorio).
- **Transitorios:**
  - El CEN tiene **24 meses** para implementar el costo de oportunidad. "Mientras dichos procedimientos y herramientas no sean implementadas [...] se mantendrán vigentes las normas [...] del decreto supremo N°125" (art. 4° transitorio). Plazo ≈ junio de 2028.
  - Tiene 36 meses para el despacho económico automático (art. 117 bis; art. 1° transitorio).
  - Mientras no haya norma técnica, el almacenamiento sin costo de oportunidad tiene costo de producción **cero** (art. 5° transitorio).
- **Prensa:** el CEN dice que "Tenemos 24 meses para implementar los costos de oportunidad en la operación" (J. P. Ávalos, CEN, en Energía Estratégica, 19-08-2026: <https://www.energiaestrategica.com/energiaestrategica/es/notes/el-costo-de-oportunidad-entra-en-escena-chile-redefine-la-operacion-economica-de-los-bess>). **No verificado** (cita de prensa), pero coincide con el decreto.

### 1.4 Potencia de suficiencia: DS 70/2023, que modifica el DS 62/2006 (Diario Oficial 05-06-2024) — **verificado en parte**

Fuente: Diario Oficial N° 43.868, 05-06-2024, CVE 2501270 (<https://energia.gob.cl/sites/default/files/dec_70_2023.pdf>).

- Define la "Cantidad de Horas de Almacenamiento" declarada al CEN.
- **Art. 1° transitorio:** por **10 años** desde la publicación, la Potencia Inicial de un SAE (o de la componente de almacenamiento de una central renovable) = Potencia Máxima × un **porcentaje de reconocimiento que depende de las horas de almacenamiento**, con interpolación lineal para fracciones de hora.
- **No verificado:** los porcentajes de la tabla. En el PDF la tabla es una imagen que no pude leer.
- Garrigues confirma que la tabla rige 10 años para instalaciones nuevas y existentes (enlace en 1.1).

**Implicancia:** una batería de 4–5 h recibe un ingreso por potencia que no depende de cómo la despache el PL. Un "solo arbitraje" **subestima** el ingreso total.

### 1.5 Servicios complementarios

- El DS 125 art. 90 permite destinar SAE a SSCC. Las baterías antiguas (BESS Andes 12–14 MW, Angamos 20–22 MW, Cochrane 20–22 MW) nacieron para control de frecuencia. **Verificado** que en los datos casi no inyectan energía: 0 MWh/día en 2026-07..09.
- La CNE trabajó en una metodología de costo de oportunidad para BESS en SSCC (Informe regulatorio SSCC, mayo de 2025: <https://www.cne.cl/wp-content/uploads/2025/05/Informe-regulatorio-SSCC.pdf>; anexo de junio de 2025: <https://www.cne.cl/wp-content/uploads/2025/06/Anexo-Informe-regulatorio-SSCC.pdf>). **No verificado**: solo leí el resumen del buscador, que cita una compensación por costo de oportunidad de ~US$ 0,19 MM en semanas tipo.

### 1.6 Qué significa esto para un "optimizador de arbitraje"

- Una batería grande del SEN **no puede ejecutar** el programa de un PL propio. Con el DS 125 propone su carga, pero el CEN la corrige y decide la descarga. Con el DS 32 el CEN decide ambas. **Contradice el plan** si el proyecto se vende como "estrategia de operación" para un BESS de 100–300 MW.
- El problema que resuelve el CEN también es un PL/MILP, pero **de costo mínimo del sistema** (DS 125 art. 99; DS 32 arts. 37–38 y 103), no de margen privado. Una batería chica con precio exógeno (*price taker*) es un caso límite razonable de ese problema: si es marginalmente pequeña, maximizar el margen al CMg es equivalente a minimizar el costo del sistema. **Inferencia mía, no verificada en norma.**
- La batería ≤ 9 MW en **autodespacho** es el caso donde el optimizador es literalmente realista. Debe además informar diariamente su programa (DS 32, art. 103).
- La remuneración de energía al CMg de la barra (DS 125 art. 94; DS 32 art. 100) hace que el **margen del PL sea el ingreso de energía correcto** de cualquier batería, sea quien sea el que la despache. Esto vale para la evaluación ex post: "¿cuánto ganó la batería X con su operación real, contra el techo?".

---

## 2. Datos de operación real en el repo

### 2.1 Qué hay — **verificado** (medido)

- **Fuente:** `data/raw/coordinador/generacion-real/*.json` (`generacion-real/v3`), filas `tipo_tecnologia = 'BESS'` con `subtipo_tecnologia ∈ {Inyección, Retiro}`.
  - Columnas útiles: `central`, `llave_opreal`, `gen_real_mw`, `fecha_hora`, `hora`, `potencia_maxima`.
  - `coordinado` y `propietario` vienen **vacíos** en las filas BESS.
  - **No hay barra.**
- **Cobertura descargada:** 2023-01..07, 2024-12, 2025-06, 2025-08, 2025-09, 2025-12, 2026-03 y 2026-06..09. Son 17 meses con 21–30 días cada uno; faltan días por HTTP 400/504, según `generacion_agregada/_notas.txt`. Se extrajeron 518.824 filas BESS.
- **Control cruzado:** en los días comunes, mi suma de filas BESS cuadra exactamente con `carga_bess` y `descarga_bess` de `generacion_horaria.parquet` (diferencia 0,0 MWh).
- **Origen de la carga:** desde 2024-12 aparece "Retiro de central" y desde 2025-08 "Retiro del sistema" / "Retiro de sistema" en `llave_opreal`. Eso permite separar la carga desde la planta FV propia de la carga desde la red.
  - En 2026-09, por día: 9.555 MWh "de central", 4.162 "del sistema" y 7.193 "Retiro" sin calificar. Las sin calificar son sobre todo BESS *stand-alone*.
- **Cuidados con los datos:**
  - Codificación rota (`Inyecci�n`).
  - Hay renombres: "BESS Tamaya" → "SAE PFV Tamaya", "BESS Bolero" → "SAE PFV Bolero", "BESS PFV COYA" → "SAE PFV Coya", "BESS Andes Solar III" → "SAE Andes Solar III". En 2025-12 algunas aparecen con ambos nombres.
  - Hay filas duplicadas por unidad (varias `llave_opreal` bajo una misma central).
  - La hora 25 del cambio de hora viene sellada a las 00:00.

### 2.2 Flota y crecimiento — **verificado** (medido)

Promedios diarios sobre los días descargados de cada mes. "Activas" = centrales con alguna hora de inyección > 0,5 MW en el mes.

| Mes | Centrales activas | Σ `potencia_maxima` activas (MW) | Σ máx. inyección observada (MW) | Descarga (MWh/día) | Carga (MWh/día) | Descarga/Carga |
|---|---|---|---|---|---|---|
| 2023-01 | 3 | 38 | 10 | 13 | 2 | — |
| 2024-12 | 16 | 1.035 | 934 | 3.076 | 3.465 | 0,89 |
| 2025-06 | 21 | 1.612 | 1.358 | 4.540 | 4.261 | 1,07 |
| 2025-09 | 26 | 2.157 | 1.831 | 4.736 | 4.332 | 1,09 |
| 2025-12 | 33 | 3.140* | 2.676 | 7.262 | 8.220 | 0,88 |
| 2026-03 | 34 | 3.626 | 2.906 | 8.180 | 8.076 | 1,01 |
| 2026-06 | 52 | 5.772 | 4.208 | 12.179 | 12.651 | 0,96 |
| 2026-09 | 56 | 6.918 | 5.329 | 18.933 | 20.911 | 0,91 |

\* 2025-12 incluye un doble conteo por renombres.

- La razón descarga/carga mensual oscila entre 0,88 y 1,09 porque la energía se arrastra entre meses y entre días faltantes. En el trimestre 2026-07..09, por central, la mayoría está entre 0,9 y 1,0 (rendimiento de ida y vuelta aparente de ~90–95 %).
- Las 3 centrales activas de 2023 (Andes, Angamos, Arica) son BESS de regulación de frecuencia o muy chicas.

### 2.3 Perfil horario típico — **verificado** (medido)

MW medios; `hora` CEN 1 = 00:00–01:00 local.

| Hora CEN | 2024-12 desc. | 2024-12 carga | 2026-09 desc. | 2026-09 carga |
|---|---|---|---|---|
| 1–8 (00–08 h) | 30–387 | ≤ 26 | 896–1.618 | ≤ 44 |
| 9 (08 h) | 2 | 172 | 278 | 645 |
| 10–17 (09–17 h) | 5–14 | 198–514 | 16–47 | 1.208–3.240 |
| 18 (17 h) | 3 | 137 | 82 | 726 |
| 19–20 | 4–7 | 29–81 | 338–1.311 | 26–308 |
| 21–24 (20–24 h) | 329–656 | ≤ 1 | 1.979–2.259 | ≤ 22 |

- **Carga:** entre las 08 y las 17 h. En 2026-09, ~98 % de la carga diaria cae en las horas CEN 9–17.
- **Descarga:** de noche. En 2026-09, ~97 % fuera de las horas CEN 9–17.
- En 2024-12 la descarga se concentraba entre las 20 y las 24 h. En 2026-09 se **alarga hasta la madrugada**: ~0,9–1,6 GW entre las 00 y las 08 h. A más baterías, la descarga se reparte en más horas, lo que es coherente con un aplanamiento del CMg nocturno.

### 2.4 Ciclos por día — **verificado** (medido), con un supuesto

Para 2026-07..09 (81 días), "horas equivalentes" = descarga diaria media / máxima inyección observada:

- Grandes FV + BESS y *stand-alone*: Víctor Jara 5,4 h; Nuevo Quillagua 5,4; Nuevo Quillagua II 5,3; San Andrés 4,9; Lile 4,8; BESS del Desierto 4,3; Libélula 4,3; Arena 3,8; Tocopilla 3,8; Andes IV 3,4; Elena 3,0; Coya 3,0.
- Con duraciones nominales de 4–5 h, eso es **≈ 0,7–1 ciclo completo por día**. La descarga se hace en un solo bloque nocturno, que se ve como ~2 "bloques" porque cruza la medianoche.
- **Supuesto:** el MWh de cada central **no está en los datos**. Solo hay `potencia_maxima`, así que los ciclos exactos necesitan el MWh de Infotécnica o de prensa.
- **Casos anómalos:**
  - BESS Arenales (300 MW): 0,6 h/día. Estaba en pruebas en junio de 2026, según el CEN vía Reporte Minero (ver 3).
  - BESS Chaca: 0,2 h/día. SAE PFV Cristales: 0,4 h/día. Probablemente también en pruebas (no verificado).

### 2.5 Una batería concreta: BESS del Desierto (Atlas Renewable Energy)

- **Ficha:** 200 MW / 800 MWh (4 h), *stand-alone*, comuna de María Elena, región de Antofagasta. Inaugurada en abril de 2025. Atlas estima que "reinyectará ~280 GWh al año" (InvestChile, 25-04-2025: <https://blog.investchile.gob.cl/en/2026/atlas-renewable-energy-launches-desert-bess-project>). **No verificado** (comunicado de prensa).
- **En los datos (verificado):**
  - Máxima inyección observada: 202 MW.
  - Descarga media en 2026-07..09: 715 MWh/día ≈ 0,89 ciclos/día sobre 800 MWh. Anualizado ≈ 260 GWh, coherente con los 280 GWh anunciados.
  - Su retiro es "Retiro" sin calificar, compatible con *stand-alone*.
- **Perfil medio en 2026-07..09 (verificado):**
  - Descarga a **potencia parcial** (30–77 MW de media) durante casi toda la noche, horas CEN 18–9.
  - Carga entre las horas CEN 10 y 17 (~80–90 MW de media). También hay **algo de carga nocturna** (10–25 MW de media entre las horas 1 y 9).
- Ese perfil no se parece al óptimo de arbitraje "a potencia plena en las 4 horas más caras". Es lo esperable de una programación central de costo mínimo con varias GW de baterías compitiendo por la misma ventana. **Interpretación mía, no verificada.**
- **Para reconstruir su margen real** (Σ_h CMg_barra,h · (iny_h − ret_h)) hace falta:
  1. Su barra de conexión. No está en `generacion-real`; buscarla en Infotécnica del CEN. **No verificado:** no la consulté.
  2. El CMg real horario de esa barra desde `costo-marginal-real/v4` (con datos desde 2025-10-15, según `docs/fuentes.md`). Trae `barra_info` y `barra_transf` y un campo `min` que sugiere resolución subhoraria (**no verificado**).
  3. Cruzar ambos para 2025-10 → 2026-09.

  Con eso se puede calcular **"captura real / techo de información perfecta"** para la misma batería y el mismo período, que es la comparación más fuerte del proyecto.
- **Otras candidatas *stand-alone*** (retiro sin calificar): BESS Arena (220 MW en operación comercial desde junio de 2026), BESS Gabriela, BESS Tocopilla, BESS Andes IV y BESS Andes Solar IIB. Para FV + BESS (Coya, Elena, Víctor Jara) el margen se complica: la carga "de central" se valora al costo de oportunidad de la FV, que es el CMg diurno a la hora de verter, no a un precio de compra.

---

## 3. Capacidad instalada de almacenamiento en el SEN

| Fecha | Cifra | Fuente | Estado |
|---|---|---|---|
| 2021-11 | 175 MW de baterías en el SEN; meta de 363 MW al 2023; meta de la Política Energética ≥ 2.000 MW al 2030 | MinEnergía, 05-11-2021: <https://www.energia.gob.cl/noticias/nacional/chile-duplicara-su-capacidad-de-almacenamiento-de-energia-en-baterias> | verificado (fuente oficial) |
| 2024-03 | BESS Coya (Engie): 139 MW / 638 MWh, María Elena; operación comercial aprobada por el CEN | Engie, 18-03-2024: <https://en.newsroom.engie.com/news/in-chile-engie-starts-commercial-operation-of-the-largest-battery-energy-storage-system-in-latin-america-7175-314df.html> | no verificado (comunicado; solo vía buscador) |
| 2024-12 | 1.035 MW (Σ potencia máxima) / 934 MW (Σ máx. observada) de BESS con inyección | medido en `generacion-real` | verificado |
| 2025-04 | BESS del Desierto (Atlas): 200 MW / 800 MWh | InvestChile (arriba) | no verificado |
| 2026-05 | 8.786 MWh en operación; la CNE proyecta +12.978 MWh entre mayo y diciembre de 2026 y > 20.000 MWh a fines de 2026 | Reporte Minero, 11-05-2026, citando a la CNE: <https://www.reporteminero.cl/noticia/noticias/2026/05/cne-almacenamiento-bess-chile-2026> | no verificado (prensa) |
| 2026-06 | En pruebas: BESS Elena 485 MW, Arenales 300 MW, Libélula 199,2 MW, Estepa Solar 188 MW, Tamarico 90 MW, Sol de los Andes 89,7 MW. En operación comercial en junio: Arena 220 MW, Punta de Talca 60 MW, Arica II 30 MW | Reporte Minero, 04-08-2026, citando el informe mensual del CEN: <https://www.reporteminero.cl/noticia/noticias/2026/08/coordinador-electrico-nacional-informe-julio-2026-bess-capacidad-instalada> | no verificado (prensa); coincide con los nombres en los datos |
| 2026-06 | Grenergy pone en marcha Elena (Oasis de Atacama), ~3,5 GWh; el complejo apunta a ~14,1 GWh | energy-storage.news y otros vía buscador (403 al abrir) | no verificado |
| 2026-09 | ACERA: 3.125 MW / 13.555 MWh en operación; 3.017 MW / 13.735 MWh en pruebas; 5.130 MW / 22.123 MWh en construcción | Energía Estratégica, 09-11-2026: <https://energiaestrategica.com/energiaestrategica/es/notes/con-5130-mw-de-baterias-en-construccion-el-cen-advierte-que-podria-saturarse-el-aporte-bess-contra-los-vertimientos> | no verificado (prensa sobre ACERA) |
| 2026-09 | 6.918 MW (Σ potencia máxima) / 5.329 MW (Σ máx. observada), 56 instalaciones con inyección | medido | verificado; coincide con operación + pruebas de ACERA (≈ 6,1 GW) |

- Faltan cifras anuales confiables de 2020, 2022 y 2023. El CEN publica un reporte mensual con capacidad por tecnología que no descargué. Pendiente: tomar la serie desde el reporte mensual del CEN o desde el "Reporte de Proyectos" de MinEnergía (<https://energia.gob.cl/sites/default/files/documentos/reporte_de_proyectos_-_junio_2026.pdf>; no lo leí).
- La duración típica de la flota es ≈ 4,3–4,6 h: 13.555 MWh / 3.125 MW según ACERA. Es coherente con las horas equivalentes medidas.

---

## 4. Evidencia pública de ingresos y rendimiento

- **Precios de captura semanales (DNV, *Power Markets Weekly Chile*):** semana del 15 al 21-06-2026 (Vol. 12 N° 49, <https://subscribe.dnv.com/power-markets-weekly-chile-vol12-num49-2026>). **Verificado** en la página.

  | Barra | Precio de captura descarga (USD/MWh) | Precio de captura carga (USD/MWh) | CMg medio (USD/MWh) |
  |---|---|---|---|
  | Crucero | 94,8 | 44,7 | 88,2 |
  | Cardones | 100,2 | 51,9 | 90,2 |
  | Pan de Azúcar | 106,3 | 51,1 | 92,4 |
  | Polpaico | 115,0 | 74,0 | 99,3 |
  | Charrúa | 86,9 | 99,2 (spread negativo) | 97,6 |

  - El precio de carga mezcla energía de la FV propia y de la red.
  - Para 2–8 de marzo de 2026, según el buscador: descarga ~54–59 USD/MWh en el norte y el centro y carga ~0,3–1 USD/MWh en el norte. **No verificado**: no abrí ese número.
  - Es la mejor serie pública de "captura" por barra. Sirve de referencia externa para validar el cálculo propio.
- **Vinken (M. Negrete Pincetic, PUC), vía Energía Estratégica, 16-11-2026** (<https://energiaestrategica.com/energiaestrategica/es/notes/chile-registra-brecha-de-38-usd-mwh-en-el-despacho-electrico-y-pone-en-evidencia-las-limitaciones-para-operar-baterias>). **No verificado** (prensa sobre un estudio privado).
  - El 13-10-2026, entre las 19 y las 23 h, el CMg real fue ~3 USD/MWh, el programado ~50 y el de una re-optimización ex post ~41 (brecha ~38 USD/MWh).
  - "Hoy las baterías operan usualmente con la consigna fija del programa de operación".
  - La descarga entra al CMg "como demanda negativa".
  - Las baterías descargan ~1.700 MW de media a las 21 h. Coincide con mis datos: 1.979 MW en la hora CEN 21 de 2026-09.
  - El mismo medio atribuye a Vinken o ACERA que en 2026 se cargaron 4,3 TWh, ~70 % en horas de CMg ≈ 0.
- **Canibalización:**
  - Argus (2026, "Chile energy storage soars despite profit worries") reporta, según el resumen del buscador, que el arbitraje se paga al CMg real (cercano a 0 en horas solares, lo que favorece la carga) y que Atlas espera que ambos ingresos caigan con más BESS. **No verificado** (403 al abrir: <https://www.argusmedia.com/en/news-and-insights/latest-market-news/2901616-chile-energy-storage-soars-despite-profit-worries>).
  - R. Castañeda (director ejecutivo del CEN) advirtió que el aporte de los BESS a reducir vertimientos "se empiece a saturar" (Energía Estratégica, 09-11-2026, enlace en 3). **No verificado** (cita de prensa).
  - **Señal propia (verificado, descriptivo):** entre 2024-12 y 2026-09 la descarga se alarga de 4 a ~12 horas nocturnas. Sin CMg por barra no puedo cuantificar todavía el spread capturado.
- **CNE, costo de oportunidad (2025):** el anexo del informe SSCC estima compensaciones de ~US$ 0,19 MM en semanas tipo (octubre de 2024 y febrero de 2025). **No verificado** (solo el resumen del buscador; enlaces en 1.5).
- **No encontré** ningún reporte público con "% del óptimo" capturado por baterías chilenas, ni ingresos anuales por MW. Tampoco un paper chileno con capturas medidas: los de ISES SWC 2025 y los repositorios de la USM que aparecieron en la búsqueda no los abrí.

---

## Qué cambia en el plan

1. **Reencuadrar el título y la pregunta.** En lugar de "optimizador que opera una batería en el SEN", usar "**¿Cuánto vale el arbitraje de energía en una barra del SEN y cuánto de ese valor captura cada estrategia?**".
   - Hay que declarar en el informe que las baterías > 9 MW las despacha el CEN (DS 125 arts. 91, 99 y 103; DS 32 art. 103) y que la energía se liquida al CMg de la barra (DS 125 art. 94), por lo que el margen del PL es el ingreso de energía correcto.
   - El caso literal del optimizador es una batería **≤ 9 MW en autodespacho**. Sugiero fijar la batería del proyecto en **9 MW / 36 MWh**: queda dentro de la norma y el supuesto de precio exógeno es creíble.
2. **Agregar una cuarta estrategia: "operación real".** Usar el perfil horario medido de una batería real (BESS del Desierto, 200/800, *stand-alone*), escalado a la batería del proyecto. O, mejor, calcular el margen de esa batería real contra el CMg de su barra.
   - La tabla final pasa a ser: techo (información perfecta) / precio pronosticado / regla simple / **real CEN**, en USD/MW-año y en % del techo.
   - Es la comparación que ningún informe público entrega (ver 4).
3. **Datos que faltan (pedir al orquestador):**
   - (a) descargar `costo-marginal-real/v4` solo para las barras de las 3–5 BESS elegidas, 2025-10-15 → último día;
   - (b) mapear central → barra con Infotécnica (no con la API; buscar la ficha pública);
   - (c) MWh de cada BESS desde Infotécnica o prensa.

   El extractor de filas BESS por central desde los JSON crudos ya está probado y cuadra con el consolidado. Conviene llevarlo a `src/energia/ingest/` como `bess_por_central.parquet`.
4. **Ventana de evaluación.** Solo hay CMg v4 desde 2025-10-15, y `generacion-real` está descargado en meses sueltos. Propuesta: 2025-12, 2026-03 y 2026-06..09 (los meses que ya están), más completar 2025-10/11 y 2026-10/11.
5. **Separar la carga desde la FV propia de la carga desde la red.** Para comparar con FV + BESS, valorar la carga "Retiro de central" al CMg de la barra: es el costo de oportunidad de no inyectar. Para *stand-alone*, todo "Retiro" se valora al CMg. Documentar que antes de 2025-08 no se distingue el origen.
6. **Advertencia de endogeneidad / canibalización.** El CMg histórico ya está deprimido de noche por la descarga de ~5 GW de baterías (Vinken; perfil medido). El techo calculado es el valor **marginal** para una batería adicional chica, no el de la flota. Agregar una sensibilidad: el techo por mes desde 2025-10 a 2026-11, para mostrar si cae el spread capturable a medida que entra capacidad (de 2,7 GW observados en 2025-12 a 5,3 GW en 2026-09).
7. **Ingresos fuera del PL.** Mencionar la potencia de suficiencia (DS 70/2023, tabla por horas de almacenamiento, 10 años), pero no modelarla. Los porcentajes de la tabla no están verificados: no inventar el número. Así el resultado se presenta como "ingreso de energía", no como rentabilidad del proyecto.
8. **Validación externa barata.** Contrastar el precio de captura de carga y descarga de la estrategia real con las cifras semanales de DNV (*Power Markets Weekly*) en las mismas barras de referencia (Crucero, Cardones, Polpaico) para 2–3 semanas.
9. **Regla simple.** Los datos muestran que la flota real **ya** carga entre las 08 y las 17 h y descarga de noche. La "regla simple" no es un hombre de paja: se parece a lo que pasa. Conviene parametrizarla con el perfil medio real (horas de carga y descarga) en vez de inventar horas.

---

## Pendientes y no verificado

- Porcentajes de reconocimiento de potencia por horas (DS 70/2023, tabla en imagen).
- Barra de conexión y MWh de cada BESS (Infotécnica).
- Si el CMg real v4 es horario o cada 15 min (campo `min`).
- Serie anual oficial de capacidad de almacenamiento 2020–2025 (reporte mensual del CEN o Reporte de Proyectos de MinEnergía).
- Textos completos de Argus, energy-storage.news (403) y del anexo SSCC de la CNE.
