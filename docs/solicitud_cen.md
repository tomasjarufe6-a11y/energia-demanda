# Borrador: solicitud de autorización al Coordinador Eléctrico Nacional

> Para que Tomás lo revise y lo envíe por el canal de contacto o de transparencia del Coordinador
> (no se envía nada automáticamente). Guardar la respuesta en `docs/fuentes.md`.

**Asunto:** Solicitud de autorización para uso académico de la API de Información Pública (SIP)

Estimados:

Soy Tomás Jarufe, estudiante de la Universidad Técnica Federico Santa María. Estoy desarrollando
un proyecto académico y sin fines comerciales de pronóstico horario de la demanda del SEN para el
día siguiente, que compara mis pronósticos con el Pronóstico Centralizado de Demanda publicado
por el Coordinador. El código es abierto y solo publico mis propios pronósticos y métricas,
citando siempre al Coordinador como fuente. No redistribuyo los datos originales.

Me registré en el portal de la API (plan "Información Pública SIP") y quisiera confirmar que el
siguiente uso está permitido según sus términos:

1. **Carga histórica única**, de forma pausada (como máximo 60 consultas por hora), de
   `generacion-real` (v3) y del pronóstico de demanda de corto plazo (v4), 2018 a la fecha.
2. **Consulta diaria automatizada** de bajo volumen (del orden de 5 a 10 consultas al día) de
   esos mismos recursos, para emitir y evaluar el pronóstico de cada día.

Además, les agradecería mucho:

- la **serie horaria oficial de demanda real del sistema** desde 2018 (la que se usa en los
  reportes mensuales del pronóstico centralizado), o la indicación de dónde descargarla, ya que
  el recurso `demanda_sistema_real` de la versión anterior de la API dejó de actualizarse;
- confirmar que, desde el 7 de octubre de 2025, la demanda real usada para evaluar el pronóstico
  **excluye la carga de los sistemas de almacenamiento**, y si la serie histórica fue recalculada;
- indicar dónde se publica el histórico del pronóstico tal como fue emitido en D−1 (Base de
  Programación, `Nod_Load.csv`) y a qué hora se emite.

Quedo atento a cualquier condición que deba cumplir.

Saludos cordiales,
Tomás Jarufe
tjarufe@usm.cl
