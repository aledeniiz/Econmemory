# Defensa UAX · guion técnico de cinco minutos
**0:00–0:45 — Problema.** No es un chatbot de conocimiento general; debe distinguir qué sabe por evidencia, qué calcula y qué desconoce. Mezclar magnitudes nominales y reales o fabricar cifras invalida una respuesta incluso si suena convincente.

**0:45–1:45 — Ingesta y persistencia.** Dos almacenes locales: SQLite con observaciones tipadas y un corpus documental fragmentado con referencias trazables. Mostrar una fila real y un fragmento con URL/página. Los metadatos de procedencia indican qué instantáneas son transcritas; advertir que originales no incluidos requieren reconciliación.

**1:45–2:45 — Recuperación.** Enrutamos preguntas a dos rutas. La cuantitativa reconoce indicador, territorio, periodo, frecuencia y unidad; selecciona series compatibles y calcula únicamente mediante código. La histórica usa Luna para interpretar la consulta, BM25 multilingüe sobre documentos incorporados y fusión de rankings. Para comparar episodios, se preservan candidatos por subpregunta.

**2:45–3:45 — Validación.** Mostrar cómo cada afirmación generativa se asocia a IDs existentes, y cómo SQL impide combinar años o unidades incorrectas. Si no hay evidencia suficiente, nos abstenemos; si se puede apoyar solo una parte, la separamos. Validar el ID no garantiza por sí solo implicación semántica. En agregados optamos por cifras publicadas con sus metadatos y nunca promediamos tasas nacionales sin ponderación validada.

**3:45–4:35 — Pruebas.** Diferenciar prueba de recuperación, exactitud de selección de filas, operación y corrección documental de extremo a extremo. C16 tiene pruebas locales sin API y comparaciones con C15. Mostrar una pregunta positiva y una negativa (no usar las del examen). No afirmar una exactitud global.

**4:35–5:00 — Limitaciones y demo.** Cobertura histórica desigual, algunas series transcritas y datos no actualizados en vivo. Abrir la aplicación precargada; registrar las cinco consultas y exportar respuestas completas y referencias al Excel.

## Preguntas de control
- ¿Dónde están los cálculos? En `stats_engine.calculate`, filas de `Catalogue.rows` parametrizadas; en hipotéticos simples, `scope.apply`.
- ¿Qué recibe Luna? Pregunta, traducción/necesidades y posteriormente fragmentos autorizados. No la clave, SQL libre, gold ni herramientas de búsqueda.
- ¿Qué sucede ante datos contradictorios? Comparación de metadatos; alternativas en la traza; si hay empate incompatible se abstiene. Prioridad de origen explícita y nunca se mezclan series.
- ¿Por qué BM25? Experimentos previos de recuperación bilingüe; permite inspección sin depender de un segundo generador. No afirmar que sea siempre superior.
- ¿Por qué no agregar PIB sin más? Se requiere unidad compatible, base, cobertura y ponderaciones; usamos agregados publicados cuando existen.
- ¿Se verifican todas las afirmaciones? Las citas pasan control formal; el respaldo semántico debe evaluarse contra fuentes. No prometer infalibilidad.
- ¿Y si falta documentación? La frase obligatoria: No dispongo de evidencia suficiente para responder.
- ¿Qué se hará ante el profesor? Inicializar sin llamadas; habilitar Luna solo con autorización y presupuesto; no cambiar corpus ni reglas tras conocer las cinco preguntas; exportar después.
