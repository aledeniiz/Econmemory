# Entrega académica · EconMemory C21
Basada en la revisión del enunciado UAX de cuatro páginas registrada en C18: aplicación en vivo con cinco preguntas desconocidas, repositorio con instrucciones/modelo único, documentación técnica, Excel oficial y exposición inicial de cinco minutos. La plantilla Excel original no está disponible en esta entrega; el botón de exportación genera cinco respuestas/referencias reales para trasladarlas a ella. No se inventan respuestas de defensa.

## Versión de entrega: C21

La aplicación actual [C21](../c21/README.md) mantiene el motor y snapshot C20-UAX congelados y añade planificación menos restrictiva, cobertura parcial explícita, síntesis comparativa y una recuperación documental reforzada. El [PDF de la arquitectura C21](EconMemory_Arquitectura.pdf) refleja estas mejoras. C20 se conserva como respaldo. Las métricas históricas de C19 y las pruebas de C20 no son una calificación generativa de C21.

## Arquitectura
```mermaid
flowchart TD
 Q[Pregunta en español] --> L{Consulta compatible con reglas locales?}
 L -->|Sí| D
 L -->|No| I[LLM único: interpretación en AST y subpreguntas]
 I --> D[SQLite local: cobertura total o parcial + Python Decimal]
 I --> R[Recuperación local y reintento acotado]
 D --> V[Validación de unidad, periodo, entidad y cálculo]
 R --> G[LLM único: síntesis y citas]
 G --> V
 V --> A[Respuesta verificable o abstención parcial]
 A --> UI[Chatbot local / exportación]
```
La API se usa exclusivamente para el mismo modelo lingüístico; no se consultan APIs de datos ni buscadores durante las preguntas. Las fuentes se incorporaron antes de ejecutar. Las trazas conservan entradas y operaciones; las citas se verifican contra fragmentos locales. La comprobación literal no acredita por sí sola causalidad o exactitud conceptual. 

## Datos y metodología
SQL y tablas normalizadas, 725.592 observaciones, 9.914 series, 7.906 fragmentos, 177 fuentes documentales. El snapshot C20-UAX sigue siendo la base de C21; no se añadieron datos en C21. Fuentes: World Bank, IMF, OECD, Eurostat, FRED, Maddison y otros organismos/documentos. El catálogo actual derivado del snapshot está en [data/catalog](../data/catalog/README.md). El inventario previo C17 en docs/results registra su snapshot (7.860 fragmentos, 174 fuentes); el delta C18 consta en sources.json, txt_manifest.json y chunks.jsonl. Metadatos de fuente, unidades y periodos en el almacén; originales adquiridos en data/raw, textos intermedios en data/text. Los fragmentos heredados con originales no disponibles son una limitación. No reconstruir los datos antes de la defensa: usar snapshot congelado y huellas. Scripts de ingestión y adquisición se mantienen para reproducibilidad de la base histórica; el snapshot contiene además el delta documental.

## Demostración
1. Preparar el entorno local y comprobar la restauración del snapshot.
2. Abrir [INICIAR_C21.cmd](../INICIAR_C21.cmd) con presupuesto autorizado y clave oculta; confirmar que la cabecera indica C21. [INICIAR_C20_RESPALDO.cmd](../INICIAR_C20_RESPALDO.cmd) es el respaldo.
3. Responder cinco preguntas del profesor sin criterios esperados en prompts.
4. Abrir una cita, mostrar fragmento y origen; mostrar inputs y unidades de cálculo.
5. Exportar las cinco respuestas, trasladar a plantilla oficial y conservar trazas.
6. Si falla la API o falta evidencia, mostrar estado explícito; no sustituir por una respuesta de demostración.

## Matriz de aceptación (revisión final UAX)
| Encargo literal | Evidencia y procedimiento | Pendiente |
|---|---|---|
| Aplicación conversacional funcional, preguntas desconocidas | [c21/server.py](../c21/server.py) e interfaz [c21/web/](../c21/web/); introducir clave al iniciar, responder 5 preguntas reales del profesor, conservar respuestas y trazas. Las [pruebas C21](../evaluation/pruebas_c21.md) verifican el camino local; C19 ejecutó 20 inéditas con el LLM como evaluación histórica. | Demostración C21 con clave y preguntas del profesor; no pregrabadas. |
| GitHub: código, ejecución y único LLM | README.md, c21/, requirements.txt, econmemory/, data/, scripts/, tests/, FREEZE.json. Configuración central: baseline/C16/runner.py y econmemory/session.py; modelo gpt-6-luna, API Responses, reasoning effort none, store false, máximo de salida por tarea, presupuesto estimado. | Repositorio de código: github.com/aledeniiz/Econmemory. Entregar también al profesor el paquete de datos congelados por el canal académico privado. |
| Documentación técnica | Diagrama anterior, procesos y justificación abajo, inventarios, RESULTADOS.md, logs y pruebas. | Ninguna documentación interna obligatoria identificada. |
| Excel cinco respuestas | `scripts/runtime/export.py`, exportación por conversación desde el chatbot local. Verifica cinco filas, respuesta, estado y referencias, con filas vacías si faltan preguntas. Incluye la frase literal en abstención parcial/total. | Registrar en vivo 5 respuestas y trasladar al fichero original del profesor si ha facilitado plantilla específica. |
| Requisito prioritario | engine.py: frase exacta «No dispongo de evidencia suficiente para responder» cuando no hay respaldo total o parcial. Las afirmaciones rechazadas no se publican. En respuesta parcial se mantiene la parte respaldada con sus referencias y se explicita la parte no justificada. tests/test_uax_contract.py ensaya casos total, parcial (rechazo de cita sin unknown), parcial (unknown), rechazo total y Excel. | Las verificaciones semánticas emplean el mismo LLM; no son garantía absoluta. |

## Justificación y procesos detallados
- **Ingesta previa:** [acquire.py](../scripts/ingesta/acquire.py) descarga fuentes durante construcción, no durante preguntas. [build.py](../scripts/ingesta/build.py) normaliza datos históricos en tablas series/obs SQLite y genera metadatos de cobertura. [ingest.py](../scripts/ingesta/ingest.py) admite PDF/TXT y CSV/XLSX/SQLite con metadatos explícitos, guarda originales y divide texto en fragmentos. [add_target_sources.py](../scripts/ingesta/add_target_sources.py) incorpora fuentes documentales puntuales. Los archivos originales se registran con URL, procedencia y, cuando se dispone, texto/metadatos y huellas. Los datos normalizados están congelados; para la defensa no se descarga/reconstruye nada. Coste y reproducibilidad motivan el snapshot local.
- **Recuperación:** econmemory/retrieval.py usa BM25 local, reformulación bilingüe, compatibilidad del episodio, selección y reranking con presupuesto de contexto. La traducción/reformulación del plan proviene del mismo modelo; no usa otro LLM. No se afirma que la ruta de producción use un embedding semántico neuronal (semantic=False). Se prioriza evidencia existente y cobertura independiente de subtareas. C21 amplía candidatos compatibles y reformula una tarea documental sin afirmaciones verificadas, de forma acotada.
- **Interpretación/generación:** econmemory/engine.py pide JSON estructurado con tareas cuantitativas, documentales o no respondibles. plan_refine.py y final_patch.py corrigen formas estructurales estrechas; quant.py ejecuta el AST cerrado con SQLite de sólo lectura y Decimal, sin generar SQL libre ni inventar observaciones. Para una tarea documental el LLM propone afirmaciones y citas, checks locales comprueban referencia, cita literal y tiempo; el mismo LLM audita soporte semántico. Se publican afirmaciones aceptadas; el contraste documental sólo selecciona pares válidos, no inventa inferencias. Se conservan trazas y coste por llamada. El control de alcance distingue una carencia no respaldada de una conclusión económica. C21 añade reparación acotada del AST, publicación de observaciones parciales y síntesis de periodos comunes, sin calcular agregados del intervalo incompleto.
- **Inventario:** comprobación local de 9.914/9.914 series con URL y 7.906/7.906 fragmentos con URL; no significa que se hayan vuelto a comprobar los enlaces web. 5.868 fragmentos heredados con original no incluido, frente a 2.038 con original incluido o hash legacy exacto. Los fragmentos conservados y URLs permiten inspección; ciertos documentos no pueden cotejarse íntegramente sin su original. La aplicación no garantiza que toda afirmación sea verdadera: la verificación literal no demuestra causalidad y el auditor no es independiente.
- **Pruebas:** [C21](../evaluation/pruebas_c21.md), [C20-UAX](../evaluation/pruebas_c20.md) y [evaluación histórica](../evaluation/README.md). C21 pasó pruebas locales sobre el snapshot real y ensayos manuales; no tiene una nueva calificación generativa global.
