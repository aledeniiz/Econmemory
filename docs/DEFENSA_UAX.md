# EconMemory C21 | Guía de defensa

## Demostración en directo

La versión que se presenta es C21. El autor ejecuta su lanzador de Windows con el corpus privado instalado. En una copia del repositorio con el snapshot restaurado, C21 se inicia con `INICIAR_C21.cmd` (puerto 8766). C20 permanece como respaldo con `INICIAR_C20_RESPALDO.cmd` (puerto 8765). Cierra la aplicación y reiníciala si un fallo previo de API bloquea la sesión. El modelo configurado en `baseline/C16/runner.py` es gpt-6-luna, con esfuerzo none y sin herramientas de navegación. La clave se introduce en la ventana de inicio y queda en memoria. Cada turno se interpreta de forma independiente.

1. Abrir la conversación «Demostración UAX». Verificar que está vacía. Si contiene ensayos anteriores, abrir una conversación nueva.
2. Introducir cada pregunta del profesor sin reformularla. Revisar la latencia al pie, la referencia junto a cada afirmación y el panel de metodología para consultar los datos de entrada.
3. Tras la quinta pregunta, exportar el Excel de la conversación. Copiar las cinco respuestas íntegras con sus referencias a la plantilla oficial. Comprobar filas y citas antes de entregarla. Un fallo de conexión debe registrarse como incidencia técnica.

## Cinco minutos para explicar la arquitectura

| Tiempo | Contenido que se muestra |
|---|---|
| 0:00–0:40 | Plantear el riesgo de confundir el PIB nominal y el real. Explicar por qué cada conclusión necesita una fuente. |
| 0:40–1:40 | Abrir el inventario y explicar cómo se separan textos y series. Mostrar URL y fecha de descarga junto con unidad, base y frecuencia. |
| 1:40–2:50 | Seguir las dos ramas del diagrama. La consulta simple se resuelve en código. Una pregunta mixta se descompone en subtareas documentales y cuantitativas. |
| 2:50–4:00 | Mostrar cómo se seleccionan fragmentos, cómo se coteja una cita y cómo se reconstruye un cálculo. Explicar la diferencia entre año del episodio y fecha de publicación. |
| 4:00–5:00 | Mostrar los límites de cobertura y la abstención parcial. Pasar al chat para las cinco preguntas desconocidas. |

## Evidencias de integración

| Formato | Tratamiento y motivo |
|---|---|
| PDF | Los informes se dividen en fragmentos con procedencia y página cuando existe. La recuperación conserva el contexto temporal. |
| TXT | Los textos de política económica y transcripciones se registran en [el manifiesto](../data/txt_manifest.json). Permiten buscar pasajes literales. |
| Descargas | [Registro de adquisición](../data/sources.json) con URL, estado, fecha y huella cuando están disponibles. Las descargas fallidas no cuentan como evidencia. |
| CSV y Excel | FRED aporta series CSV como UNRATE. Maddison 2020 aporta series históricas en XLSX. Se normalizan antes de consultar. |
| SQLite | Las tablas series y obs conservan definiciones y observaciones. El motor abre la base en modo de solo lectura y aplica funciones permitidas con Decimal. |

[Inventario](../data/catalog/README.md) · [Ingesta](../scripts/ingesta/ingest.py) · [Construcción](../scripts/ingesta/build.py) · [Recuperación](../econmemory/retrieval.py) · [Generación y validación](../econmemory/engine.py)

## Qué recibe el modelo

Las consultas directas compatibles se calculan sin llamadas. Para las demás, el intérprete recibe pregunta, instrucciones y catálogo de definiciones. La redacción documental recibe la subtarea, contexto y pasajes seleccionados. El mismo modelo revisa las afirmaciones contra las citas y puede seleccionar pares de afirmaciones ya respaldadas. La recuperación, el control de referencias, los filtros temporales y los cálculos se ejecutan localmente. El modelo no busca información fuera del corpus.

## Criterios de respuesta

- El PIB sin especificar se interpreta en la ruta directa como total nominal en USD corrientes. Sin año se identifica el último disponible. Las series reales muestran su base.
- Se exige una definición común para comparar series. Ante discrepancias se conserva la procedencia de la serie elegida. No se promedian fuentes incompatibles. La prioridad de selección está en [quant.py](../econmemory/quant.py).
- Se emplean agregados publicados. Las series continentales de crecimiento de la ONU usan ponderaciones de 2020 según la ficha. La composición exacta año a año no siempre está documentada. El sistema advierte de ese límite para los agregados identificados.
- Ante falta de respaldo se indica «No dispongo de evidencia suficiente para responder». En una respuesta parcial se distingue el resultado acreditado de la información pendiente. Una cita literal no garantiza que la interpretación sea correcta.

## Pruebas y alcance

Ejecutar `python test_uax_live.py` desde `.econmemory-local/`, con los datos restaurados. Se comprobaron seis consultas locales, incluidas las preguntas 4, 7 y 8 del anexo, con 8, 15 y 48 filas respectivamente. Se verificaron número de filas, presencia de URL, abstención parcial en los agregados ensayados y ausencia de llamadas al modelo. Estas comprobaciones no evalúan la calidad de las explicaciones históricas. Las [pruebas originales](../evaluation/README.md) corresponden al motor congelado. La prueba en vivo requiere la sesión del autor y las cinco preguntas reales.
