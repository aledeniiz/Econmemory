# Defensa de cinco minutos · EconMemory C21

**0:00–0:45 — Problema.** «Responder sobre un siglo de economía exige distinguir periodos, unidades y fuentes. Un modelo puede redactar una explicación convincente y mezclar magnitudes nominales y reales. EconMemory intenta que cada conclusión sea reconstruible, no sólo que suene correcta».

**0:45–1:35 — Método.** «La versión que presentamos es C21. Usamos un único LLM para entender la pregunta y redactar a partir de evidencias. La recuperación de documentos es local. Cuando la pregunta pide una comparación matemática, el modelo especifica entidades, periodos y operación; SQLite obtiene las observaciones y Python calcula. No delegamos una resta ni un ranking en el texto generativo».

**1:35–2:30 — Fuentes.** «La base integra más de 725 mil observaciones y 7.906 fragmentos, con metadatos de series y procedencia. No asumimos que la cobertura es universal, sobre todo en periodos antiguos. Las fechas del hecho y de publicación no son equivalentes. Cualquier consulta sin evidencia suficiente conserva esa limitación».

**2:30–3:45 — Validación.** «Una afirmación documental debe citar un fragmento recuperado. Las magnitudes deben corresponder al indicador, unidad y periodo. En C21, la abstención puede ser parcial: si faltan años, se muestran los observados sin interpolar; los cálculos del intervalo completo exigen cobertura completa. Una cita literalmente correcta no garantiza por sí sola una conclusión causal».

**3:45–5:00 — Resultados y transición.** «C19 obtuvo 9,25/10 en 20 preguntas inéditas internas y 8,82 en 38. En las mismas 18 preguntas pasó de 7,22 a 8,33. La verificación más estricta de coherencia de las 20 inéditas baja a 8,00. No es una nota externa y las muestras son pequeñas. La base C20 pasó 63 pruebas locales. C21 conserva esa base, añade cobertura parcial, síntesis comparativa y recuperación reforzada, y pasó sus pruebas locales específicas. No tiene una nueva nota generativa global. Ahora probaremos las preguntas del profesor y exportaremos evidencias».

## Preguntas previsibles
- ¿Por qué no un RAG normal? Porque narrar y calcular son tareas distintas; separar las operaciones permite reproducir resultados y rechazar unidades incompatibles. No afirmar superioridad estadística sin baseline emparejado.
- ¿Cuántos LLM? Uno: gpt-6-luna en la API; Python/SQLite no son LLM. No se obtiene información económica externamente durante consultas.
- ¿Cómo evita alucinaciones? Recuperación, verificación literal, validación de afirmaciones y abstención. No las elimina matemáticamente.
- ¿Qué significa 9,25? Utilidad interna con 20 nuevas, puntos 1/0,5/0; no precisión universal ni nota del profesor.
- ¿Por qué no ONNX? No se han obtenido pesos exportables ni demostrado conversión del modelo API; cambiarlo invalidaría la comparación.
- ¿Qué datos faltan? Cobertura desigual y originales heredados incompletos; explicitar el alcance, no imputar por intuición.
- ¿Qué sucede sin API? La recuperación y cálculo local funcionan, no se simula la interpretación/síntesis generativa.
