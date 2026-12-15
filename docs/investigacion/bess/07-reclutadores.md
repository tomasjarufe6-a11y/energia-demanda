# Tema 7 (BESS): qué valoran reclutadores y hiring managers en un portafolio de IA/ML (2025–2026)

Investigación del 15-dic-2026. Solo lectura y web. Cada afirmación lleva fuente, fecha y estado:

- **verificado**: leí la fuente primaria (oferta de trabajo, paper, encuesta, comunicado o el texto del autor citado).
- **opinión**: blog, post, guía de curso o comentario de un practitioner. Sirve para ver tendencias, no como dato.
- **no verificado**: solo lo vi en un agregador o en el extracto del buscador, o la página no se dejó leer.

Advertencia general: **no existe una encuesta rigurosa y reciente sobre qué miran los reclutadores en un portafolio de ML.** Casi toda la evidencia directa es de practitioners y de ofertas de trabajo. Por eso, abajo las ofertas reales pesan más que los blogs.

---

## 1. Qué hace destacar un proyecto y qué lo hunde

### 1.1 Evidencia más sólida

| Afirmación | Fuente | Estado |
|---|---|---|
| "The strongest signal is past experience, especially experience similar to the job." Los proyectos propios cuentan como esa experiencia y conviene "put them online and highlight them in your resume". Un reclutador mira un CV en promedio **7,4 s**. | Chip Huyen, *ML Interviews Book* §2.1.3 — https://huyenchip.com/ml-interviews-book/contents/2.1.3-what-signals-companies-look-for-in-candidates.html (libro en línea, ~2021) | **verificado** (el texto de Huyen; el 7,4 s ella lo toma de un estudio de Ladders, que no revisé) |
| Un ingeniero de ML/IA debe **evaluar** cualquier modelo que use, aunque sea una API de LLM: "having a basic understanding of evals is key for anyone building ML-powered products". En la entrevista de profundidad, el candidato presenta un proyecto que elige él y se juzga el rigor. | Eugene Yan, "How to Interview and Hire ML/AI Engineers", 7-jul-2024 — https://eugeneyan.com/writing/how-to-interview/ | **verificado** (texto del autor; él contrata) |
| Repos que cumplen más puntos del *ML Code Completeness Checklist* (dependencias, código de entrenamiento, código de evaluación, modelos, **README con tabla de resultados y comandos exactos para reproducirlos**) tienen más estrellas. Los que cumplen los 5 tienen mediana de 196 estrellas (repos oficiales de NeurIPS 2019). | Papers with Code, *releasing-research-code* — https://github.com/paperswithcode/releasing-research-code | **verificado** (es correlación, no causa) |
| La fuga de información (*leakage*) afectó al menos **294 papers en 17 disciplinas**. En su caso de estudio, la ventaja de los modelos complejos desaparece al corregir la fuga. | Kapoor y Narayanan, *Patterns* 4(9), 4-ago-2023 — https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856/ | **verificado** (respalda el valor de los "tests de fuga" como señal) |
| Fórmula de CV: "Accomplished [X] as measured by [Y], by doing [Z]". Verbo activo, número, línea base y cómo se logró. | Laszlo Bock (exjefe de People Operations de Google), post en LinkedIn, 29-sep-2014; reproducido en https://www.calstatela.edu/sites/default/files/formula_for_a_winning_resume.docx | **verificado** (copia del post original) |
| Encuesta informal a más de 60 hiring managers (React): la mayoría mira el sitio personal, pero **no tenerlo casi no resta**. Un sitio sobrediseñado o mal hecho **puede restar**. Recomiendan READMEs detallados, blog y CV. El CV se forma una impresión en 60–90 s. | Profy.dev, 6-ago-2021 — https://dev.to/profydev/this-survey-among-60-hiring-managers-reveals-don-t-waste-your-time-on-a-react-portfolio-website-17ge | **opinión** (muestra chica y autoseleccionada, de frontend) |

### 1.2 Consenso de practitioners (opinión, pero muy repetido)

- **Problema propio y decisión real > dataset de tutorial.** "Frame every project around a decision someone needs to make." Los proyectos de Titanic, Iris o House Prices indican que terminaste el curso, no que sabes plantear un problema. El razonamiento documentado y los intentos fallidos convencen más que el *accuracy*. — Statology, V. Chugani, 16-jun-2026 — https://www.statology.org/what-titanic-iris-and-house-prices-say-about-your-portfolio/ — **opinión**
- **Línea base, validación, frontera de servicio y plan de monitoreo** en cada proyecto de ML. Cada proyecto necesita un consumidor, una decisión o una pregunta de negocio. Las herramientas se agregan solo cuando hacen falta. — DataTalks.Club wiki — https://datatalks.club/wiki/portfolio-projects — **opinión**
- **Un proyecto end-to-end bien pensado vale más que varios clones de Kaggle.** — Educative — https://learn.educative.io/the-ai-project-that-got-me-hired-as-an-ml-engineer — **opinión**
- **Desplegado y clickeable:** "A deployed link that a hiring manager can actually click is worth more than a notebook with clean output." Piden una sección "Where this breaks and why" y cuidar el costo (tokens, latencia, USD por 1.000 consultas). — Dataquest, 4-jul-2026 — https://www.dataquest.io/blog/ai-projects/ — **opinión** (es material de un curso)
- **Lo que hunde un proyecto:** Titanic/MNIST sin nada más, notebooks sin explicación, métricas sin línea base, *wrappers* de ChatGPT ("el todo-app de 2026"). Un blog dice que "~70 % de los candidatos tiene un wrapper", pero **no da fuente**. — https://tonyx1998.github.io/modern-ai-engineer-guide/docs/career/career-portfolio ; https://www.kdnuggets.com/5-portfolio-mistakes-that-keep-data-scientists-from-getting-hired — **opinión**; esa cifra **no verificada, no usar**.
- **En GitHub miran la estructura del proyecto, los tests y el historial de commits**, no el gráfico de contribuciones ni las animaciones del perfil. La revisión inicial es rápida. — https://soltech.net/what-do-hiring-managers-actually-look-for-in-a-github-portfolio/ ; https://underdog.io/blog/what-hiring-managers-look-for-on-github — **opinión**. No encontré ningún número fiable de "segundos por repo".

### 1.3 Contexto de mercado

- LinkedIn *Jobs on the Rise 2026* (7-ene-2026): **AI engineer es el rol de más rápido crecimiento en EE. UU.** por segundo año. Entre las habilidades citadas para ese rol están RAG, LangChain y PyTorch. — https://news.linkedin.com/2026/2026-Davos-Press-Release ; cobertura: https://www.techrepublic.com/article/news-fastest-growing-tech-jobs-2026/ — **verificado** en el titular; el detalle de habilidades viene de la prensa: **no verificado**.
- Stack Overflow Developer Survey 2025 (29-jul-2025, más de 49.000 respuestas): 31 % usaba agentes de IA. El **87 % se preocupa por la exactitud de lo que dicen los agentes** y el 81 % por la privacidad y la seguridad. — https://stackoverflow.blog/2025/07/29/developers-remain-willing-but-reluctant-to-use-ai-the-2025-developer-survey-results-are-here/ — **verificado** (vía resumen del blog oficial). Lectura: la confianza es el cuello de botella, así que **mostrar evaluación y verificación es justo lo escaso**.

---

## 2. IA aplicada en 2026: qué se considera serio

| Señal | Fuente | Estado |
|---|---|---|
| "Find the simplest solution possible, and only increasing complexity when needed." Distingue *workflows* (caminos fijos en código) de *agentes*, que solo se justifican cuando hace falta flexibilidad. Hay que invertir en la interfaz de herramientas (ACI: documentación de la herramienta, parámetros que hagan difícil equivocarse). Recomienda pruebas en sandbox y *guardrails*. | Anthropic, "Building effective agents", 19-dic-2024 — https://www.anthropic.com/engineering/building-effective-agents | **verificado** |
| Gartner: **más del 40 % de los proyectos de IA agéntica se cancelará a fines de 2027** por costos, valor poco claro o falta de control de riesgos. Define el **"agent washing"**: rebautizar chatbots o RPA como "agentes". Solo ~130 de miles de proveedores serían reales. | Gartner, 25-jun-2025 — https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027 | **verificado** (comunicado oficial) |
| **Evals:** empezar por el análisis de errores, no por métricas genéricas de moda ("hallucination", "toxicity"). Si pasas el 100 % de tus evals, no estás exigiendo al sistema. | Hamel Husain, "Your AI Product Needs Evals", mar-2024 — https://hamel.dev/blog/posts/evals/ ; Husain y Shankar en Lenny's Newsletter, sep-2025 — https://www.lennysnewsletter.com/p/building-eval-systems-that-improve | **opinión** (practitioner muy reconocido) |
| **LLM como interfaz a un solver (OptiGuide, Microsoft):** el LLM **no resuelve**. Traduce una pregunta "what-if" a un **cambio en los datos de entrada del optimizador**, vuelve a correr el solver y explica el resultado. Se usó en producción en la cadena de suministro de Azure e incluye un benchmark para medir la exactitud. | Li, Mellou, Zhang, Pathuri, Menache, arXiv 2307.03875 (2023) — https://arxiv.org/abs/2307.03875v2 ; blog MSR — https://www.microsoft.com/en-us/research/blog/optiguide-genai-for-supply-chain-optimization/ | **verificado** (resumen y extracto del paper) |
| Lo mismo en energía: un agente LLM que usa un MIP como herramienta para despachar cargadores en una microrred, con agentes de **validación** de factibilidad física (NeurIPS 2025). Otro trabajo traduce lenguaje natural a unit commitment con **validación y reparación en el ciclo** antes de resolver. | https://neurips.cc/virtual/2025/137234 ; arXiv 2508.08147 — https://arxiv.org/abs/2508.08147v1 | **verificado** (resúmenes) |
| Un proyecto de IA creíble muestra: un set chico de evaluación con ejemplos de pasa/falla, etiquetas de falla, notas de latencia y costo, trazas, y cómo maneja preguntas no soportadas. "Las mejores muestras no son demos genéricas de chatbot." | DataTalks.Club wiki, snapshot dic-2026 — https://datatalks.club/wiki/ai-engineering-portfolio-projects | **opinión** |
| Un "agente" que solo es "un LLM en un bucle con unas herramientas" se queda corto. Hacen falta estado, condiciones de parada, límites de costo y evaluación por paso. | Dataquest (CTO A. Pershyna), 4-jul-2026 — https://www.dataquest.io/blog/ai-projects/ | **opinión** |

**Conclusión de la sección.** El uso serio en 2026 cumple cuatro cosas:
1. El LLM hace lo que solo un LLM puede hacer: entender lenguaje y explicar.
2. Los números salen de un componente verificable: solver, modelo o SQL.
3. Hay un set de evaluación propio con tasa de acierto, costo y latencia.
4. Tiene guardrails: esquema validado, rechazo fuera de dominio, límite de tokens.

El proyecto C, tal como está planteado, calza exactamente con el patrón OptiGuide. Eso es uso serio, no moda, **siempre que se mida**.

---

## 3. Sector energía: qué piden las ofertas reales

### 3.1 Software y trading de baterías (global)

| Empresa / rol | Qué pide (citado) | Estado |
|---|---|---|
| **Modo Energy**, Backend Engineer (AI Analyst), Londres | "AI Analyst": asistente LLM en Modo Terminal que responde en lenguaje natural sobre sus datos de mercado. Orquestación con LangChain sobre FastAPI. **Diseñar herramientas para que el LLM consulte datos de mercado eléctrico, con guardrails y salidas que quepan en el presupuesto de tokens.** "Building monitoring and evaluation infrastructure." Conocer mercados eléctricos es deseable. | **verificado** — https://builtin.com/job/backend-engineer/8452731 (oferta retirada el 6-mar-2026) |
| Modo Energy, otras ofertas de Python | Pipelines de recuperación, *tool-calling*, servidores MCP y agentes que exponen sus datos. | **no verificado** (agregadores; Greenhouse no mostró el detalle) — https://www.climatetechlist.com/job/modo-energy-python-engineer-ai-llms-4A0xh8xqvs98Ia |
| Modo Energy, Data Scientist (Forecasting EE. UU.) | Pronósticos de mercado, proyecciones de ingresos, **modelos de despacho**; Python y SQL; "comfort building tools and workflows with AI". | **no verificado** (extracto del buscador) — https://job-boards.greenhouse.io/modoenergy/jobs/4938742101 |
| **Tesla Autobidder**, Sr. ML Engineer | "Experience in shipping production models in time series forecasting or reinforcement learning". Pronóstico de precios eléctricos; Python (4+ años); librerías xgboost, lightgbm, pytorch, **Nixtla, Pytorch-Forecasting, Darts**; ERCOT/CAISO/PJM; pipelines para desplegar y **monitorear** modelos. | **verificado** — https://career.com/job/tesla/sr-machine-learning-engineer-autobidder/j202410121006331914560 (publicada 18-mar-2025, cerrada) |
| Tesla Autobidder, Sr. Algorithms Engineer | Formular y resolver optimización con límites de transmisión, rampas y reservas; LP, CPLEX. | **no verificado** — https://www.dice.com/job-detail/579c07f7-6071-4a71-84f0-6b77a2de7c65 |
| **Fluence (Mosaic)**, Senior/Staff Optimization Engineer | Python avanzado; desplegar modelos de optimización en producción con Gurobi/Xpress/CPLEX; contenedores, Kubernetes, CI/CD; mercados CAISO/ERCOT/PJM/NEM. Es senior (5–8+ años). | **no verificado** (la oferta de Lever dio 404; extractos de Built In) — https://builtin.com/job/senior-optimization-engineer/3626855 |
| **Habitat Energy**, Data Scientist / Quant | Trading de baterías en mercados day-ahead, intradía y de balance; *revenue stacking*; **visualización y comunicación con stakeholders**; Python, SQL, AWS, scikit-learn. | **no verificado** (agregadores) — https://builtin.com/job/quantitative-analyst/6581646 |
| Flower (Suecia), Plus Power, otras de BESS | "Pyomo or SciPy … Gurobi or **HiGHS**". "Pyomo, CVXPY" y LP/MILP. | **no verificado** (agregadores; Flower dio 410) — https://jobgether.com/offer/66575a813c315e67a203d9c3-principal-energy-storage-software-optimization-engineer---remote |

**Patrón.** Las habilidades que más se repiten son:
- Python + SQL.
- Pronóstico de series de tiempo **en producción y monitoreado**.
- LP/MILP con Pyomo/CVXPY y un solver.
- Conocimiento de reglas de mercado.
- Traducir resultados a **ingresos** (revenue).
- Cada vez más, **LLM con tool-calling sobre datos de mercado con evals** (Modo).

Tu stack (Pyomo + HiGHS, pronóstico con evaluación formal, LLM → escenarios) calza casi uno a uno.

### 3.2 Chile

| Hecho | Fuente | Estado |
|---|---|---|
| Valgesta Nueva Energía (consultora) busca estudiantes en vía de titulación (práctica, memoria o trabajo) para Regulación y Mercados, **Modelación** (simulación de la operación del SEN, "conocimiento en programación y manejo de bases de datos") e **I+D** ("desarrollo de modelos computacionales internos", automatización). Pide "dominio de al menos un lenguaje de programación" e inglés intermedio. Postulación hasta el 28-dic-2025. | https://eli.usm.cl/wp-content/uploads/2025/12/20251212_VNE-Oferta-Laboral-Diciembre-2025.pdf (bolsa de la USM, dic-2025) | **verificado** |
| Oferta de modelación del mercado eléctrico en Chile: 5+ años en despacho y **costos marginales**, modelos PLP, PCP y PLEXOS, **Python y SQL**. | Extracto de Indeed vía buscador — https://cl.indeed.com/q-python-empleos.html?start=60 | **no verificado** (sin fecha ni empresa confirmadas) |
| Transelec busca Data Scientist (ML/IA sobre operación de activos); el grupo Colbún (efizity) busca Ingeniero Data Science Junior. | https://www.getonbrd.com/jobs/programming/ingeniero-data-science-junior-efizity-santiago | **no verificado** (no leí los requisitos) |
| BESS en Chile, nov-2026: **3.125 MW en operación y 5.130 MW en construcción** (ACERA, sep-2026). El director ejecutivo del CEN advierte que el beneficio de absorber vertimientos "podría llegar un momento" en que se sature, y que ganarán peso los **servicios complementarios** y el BESS como alternativa a obras de transmisión. | Energía Estratégica, 9-nov-2026 — https://energiaestrategica.com/energiaestrategica/es/notes/con-5130-mw-de-baterias-en-construccion-el-cen-advierte-que-podria-saturarse-el-aporte-bess-contra-los-vertimientos | **verificado** (prensa sectorial que cita al CEN y a ACERA) |
| El estudio de fuerza laboral del Ministerio de Energía y el BID (informe 1, may-2024) **no nombra perfiles de datos o IA** entre las ocupaciones emergentes. Solo menciona "TIC y servicios tecnológicos" y "Técnico/a especialista en informática". | https://energia.gob.cl/sites/default/files/documentos/estudio_de_fuerza_laboral_sector_energia_2025.pdf (pp. 15–16) | **verificado**. Lectura: en Chile el perfil "datos + mercado eléctrico" no está mapeado oficialmente. Es un nicho, y conviene explicarlo en el CV con palabras del sector (costos marginales, PLP, SEN). |

No encontré ofertas públicas del Coordinador para pronóstico con Python (solo una práctica en Confiabilidad, dic-2025: https://laetitia.usach.cl/jobs/823995 — **no verificado**).

---

## 4. Presentación

### README (los primeros 10 renglones)
GitHub recomienda que diga qué hace el proyecto, por qué es útil, cómo empezar, dónde pedir ayuda y quién lo mantiene (https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes — **verificado**). Papers with Code agrega una **tabla de resultados y los comandos exactos para reproducirlos** (**verificado**, arriba). Con eso, el orden propuesto es:

1. Una frase con la pregunta y **el resultado con número** ("Mi pronóstico día-siguiente bate al del Coordinador en X % de MAE en N días fuera de muestra; DM p = …").
2. Badges: CI, último registro sellado, licencia, link al sitio.
3. GIF o imagen de 10 s: el gráfico vivo o el simulador.
4. Tabla de resultados con línea base, intervalo de confianza y período.
5. `uv run make reproduce` (o similar): **un comando** que reproduce la tabla.
6. "Cómo sé que no me engaño": pre-registro, walk-forward, tests de fuga.
7. "Dónde falla y por qué" (recomendado por Dataquest y DataTalks, **opinión**).
8. Arquitectura en un diagrama; limitaciones; siguiente paso.

### Sitio web (30 segundos)
No hay estudio con números. El consenso (**opinión**) es: lo que mira primero es un titular con el resultado, si está vivo y un link al código. Un sitio sobrediseñado puede restar (Profy.dev, **opinión**). El tema 9 (`../09-presentacion.md`) ya cubre la portada "en 10 segundos".

### CV
Fórmula XYZ de Bock (**verificado**). Un renglón por proyecto con número, línea base y método. Tres renglones porque el CV se mira en segundos (Huyen; **verificado** como cita).

### GitHub pinned y LinkedIn
No hay evidencia primaria sobre esto. La recomendación de practitioners es: 3 repos *pinned* con descripción de una línea y *topics*, un README de perfil corto, y un post por proyecto con **un gráfico + un número + un link** (**opinión**). El resultado negativo honesto de fútbol es material bueno para un post ("pre-registré, lo dejé correr en vivo y no le gané al mercado: esto aprendí"), porque muestra la disciplina de evaluación que Yan y Husain ponen en el centro.

---

## 5. Señales de seniority que estos proyectos pueden mostrar

Cada una ligada a evidencia:

1. **Pre-registro con fecha verificable** (commit o hash antes de ver resultados). Combate el sobreajuste a la evaluación; apoyo indirecto en Kapoor y Narayanan (**verificado**).
2. **Registro sellado en vivo** (GitHub Actions): es "producción y monitoreo" a escala de estudiante, lo que piden Tesla y Modo (**verificado**).
3. **Tests de fuga automáticos** en CI (compuerta de información, asserts de timestamps) (Kapoor y Narayanan, **verificado**).
4. **Comparación contra una línea base fuerte y oficial** + prueba estadística (Diebold-Mariano) + intervalos (conformales).
5. **Reproducibilidad en un comando** + versiones fijadas (checklist de Papers with Code, **verificado**).
6. **CI con tests** (estructura, tests e historial que miran en GitHub, **opinión**; CI/CD en Fluence, **no verificado**).
7. **Resultado en dinero con supuestos explícitos** (revenue: Modo, Habitat; **parcialmente verificado**).
8. **Evals del LLM**: set propio, tasa de acierto, análisis de errores, costo y latencia por consulta (Husain, opinión; Modo "evaluation infrastructure", **verificado**).
9. **Guardrails**: esquema validado, rechazo fuera de dominio, límite de tokens (Modo y Anthropic, **verificado**).
10. **Auditoría independiente / revisión adversarial** documentada, y **postmortem** honesto (DataTalks, **opinión**).
11. **Decir "no gané"** cuando corresponde: es raro y creíble (inferencia mía, sin fuente).

---

## 6. Lo que no pude verificar

- Cuántos segundos mira un reclutador un repo o un sitio: no hay estudio.
- Que "70 % de los candidatos tiene un wrapper": sin fuente.
- Los requisitos actuales de Fluence, Habitat, Flower y del Coordinador: las páginas oficiales dieron 404/410 o no mostraban el detalle; solo vi agregadores.
- El detalle de habilidades de LinkedIn Skills on the Rise 2026: solo prensa.
- Qué miran específicamente las generadoras chilenas (Colbún, Engie, AES Andes) en proyectos de datos: no encontré ofertas con requisitos legibles.

---

## Qué aplico (priorizado, máximo 15)

1. **Narrativa única en la portada: "del pronóstico a la decisión, medido honestamente".** Fútbol = disciplina de evaluación (pre-registro, resultado negativo). Demanda = pronóstico que compite con el oficial. BESS = decisión que vale dinero. Tres tarjetas, cada una con la pregunta, **un número titular**, el estado "vivo/cerrado" y links a la web y al repo.
2. **Proyecto C, el número que importa en dinero:** "% del techo (información perfecta) capturado" por la estrategia con pronóstico vs la regla simple, en USD/MW-año (o CLP/MWh) con costos marginales reales de una o dos barras del SEN. Supuestos explícitos: eficiencia ida y vuelta, degradación, potencia/energía (p. ej. 4 h, la duración típica en Chile). Es el lenguaje de Modo y Habitat (*revenue*).
3. **Proyecto C, chat estilo OptiGuide, construido "en serio" y como capa opcional, después del núcleo:** el LLM solo rellena un esquema de escenario validado (Pydantic); el solver calcula; el LLM explica citando los números del solver. Publicar:
   - un **set de evals** (~50–100 preguntas con respuesta conocida, incluidas preguntas fuera de dominio que debe rechazar);
   - la tasa de acierto de la traducción;
   - el **costo por consulta y la latencia** (mediana y p95);
   - el **límite de tokens**.

   No llamarlo "agente autónomo" (evitar el *agent washing* de Gartner); llamarlo "interfaz en lenguaje natural al optimizador". Calza casi literal con la oferta del *AI Analyst* de Modo.
4. **Proyecto C, sensibilidad e interpretación chilena:** una figura de cómo cambia el valor del arbitraje con la duración y la eficiencia, y un párrafo sobre la advertencia del CEN (saturación del arbitraje por vertimientos → servicios complementarios como extensión futura). Muestra criterio de mercado, no solo código.
5. **Proyecto B, titular cuantificado y defendible:** mejora de MAE/RMSE vs el pronóstico oficial en MW y %, con DM p-valor, período fuera de muestra, cobertura de los intervalos conformales y una línea base naïve estacional. Si no le gana, decirlo igual que en fútbol.
6. **Bloque "Cómo sé que no me engaño", idéntico en los 3 repos y en la web:** pre-registro con hash y fecha, registro sellado (link al workflow), walk-forward, tests de fuga en CI, auditoría independiente y postmortem. Es la señal de seniority más diferenciadora del portafolio.
7. **README estándar en los 3 repos** (orden de §4): frase con resultado → badges → GIF → tabla de resultados con línea base e IC → **un comando para reproducir** → "dónde falla" → limitaciones. Escribir en **inglés** (Modo, Habitat, Tesla y Fluence contratan en inglés), con un link a la versión en español o en la web.
8. **CI visible y tests reales** en los 3 repos (badge verde): tests de fuga, test del optimizador (casos con solución conocida a mano, p. ej. 2 horas de precio alto/bajo) y test del esquema del LLM.
9. **Alinear el vocabulario con las ofertas** (README "Tech" y CV): Python, SQL, Pyomo + HiGHS (y "solver-agnostic: Gurobi/CPLEX vía Pyomo"), LP/MILP, pronóstico de series de tiempo (si se usa, StatsForecast/Nixtla), Chronos-2, conformal, GitHub Actions; en Chile, "costos marginales", "SEN", "Coordinador".
10. **CV con fórmula XYZ**, un renglón por proyecto, p. ej.: "Construí un optimizador LP (Pyomo/HiGHS) de baterías con costos marginales reales del SEN; la estrategia con pronóstico captura X % del ingreso de información perfecta vs Y % de una regla simple". Igual para B y A (A: "pre-registré y operé en vivo N partidos; resultado: no supera al mercado, ROI −Z %, IC …").
11. **GitHub:** fijar los 3 repos; descripción de una línea con el número; *topics* (energy, forecasting, optimization, battery-storage, conformal-prediction); un release con tag por hito; un README de perfil de 5 líneas con link a la web. Sin animaciones.
12. **LinkedIn:** un post por proyecto (gráfico + número + link + "qué aprendí"). Empezar por el **resultado negativo de fútbol** (honestidad + método) y cerrar con BESS + chat. Etiquetar el tema, no a personas.
13. **Web sobria y rápida:** nada que parezca sobrediseñado. Cada página de proyecto con "resultado en 10 s" arriba, el simulador de C como pieza interactiva central y una página de **postmortem/limitaciones** por proyecto.
14. **Evitar:** "agente" sin evals; métricas sin línea base ni IC; cifras en dinero sin supuestos; notebooks sueltos como entregable principal; promesas de "le gano al mercado/Coordinador" antes del resultado pre-registrado.
15. **Orden de trabajo:** terminar el núcleo de C (LP + techo/pronóstico/regla + número en dinero + README + CI) **antes** del chat LLM; el chat suma solo si sale con evals y costo publicados. Para Chile (consultoras tipo Valgesta, que piden programación y modelación del SEN), lo que más vende es B + el núcleo de C; para software de energía global (Modo), el chat con evals es el diferenciador.
