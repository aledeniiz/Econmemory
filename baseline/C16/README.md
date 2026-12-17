# EconMemory C16 · La memoria económica (UAX)
Prototipo local-first de recuperación documental y análisis estadístico histórico. Solo se permite GPT-6 Luna como modelo generativo, opcional y deshabilitado por defecto. No usa APIs de búsqueda ni navegación, y nunca delega los cálculos estadísticos en el modelo.

## Arranque
Python 3.11 o 3.12; instalar dependencias desde `requirements.txt` (si faltan). Extraer el ZIP conservando la estructura de directorios.
```bash
python -m pip install -r requirements.txt
python C16/app.py
```
Escriba una pregunta en español. Use `/exportar` para crear el CSV de las cinco últimas consultas (abrir en Excel y copiar a la plantilla oficial) y `/fin` para salir. El JSON de sesión conserva todas las observaciones, alternativas candidatas, referencias y respuestas. El modo local no ejecuta generación documental: recupera candidatos y se abstiene. La carga inicial del catálogo puede tardar varios segundos; precalentar antes de la defensa.
```bash
python C16/app.py --question "¿Cómo evolucionó el desempleo en España entre 2008 y 2015?"
```
Para la defensa, únicamente si se autoriza un gasto posterior: `python C16/app.py --luna --budget 0.05`. Introducir clave por terminal oculta. Presupuesto local estimado acumulado (no facturación); detenerse ante errores o llamadas inciertas. Verificar límites de cuenta previamente; el laboratorio C16 gastó 0 USD. Nunca cargar la clave en GitHub. No subir datos de sesión si incluyen información privada.

## Arquitectura
```mermaid
flowchart TD
 Q[Pregunta en español] --> R{Clasificador local}
 R -->|Estadística| P[Plan tipado indicador territorio periodo unidad]
 P --> S[Catálogo dinámico y SQLite de solo lectura]
 S --> C[Validación de alcance y cálculo Python]
 C --> O[Respuesta y referencias de series]
 R -->|Histórica| L[Luna: interpretación opcional]
 L --> B[BM25 multilingüe y fusión de resultados]
 B --> E[Paquete de evidencias]
 E --> G[Luna: afirmaciones y referencias estructuradas]
 G --> V[Validación de IDs y contrato]
 V --> O
 R -->|Mixta| P
 R -->|Mixta| L
 O --> J[Registro JSON y exportación para Excel]
```
Sin Luna, la ruta documental utiliza proyección bilingüe local para recuperar candidatos y marca generación pendiente. No trata candidatos como respuestas. La ruta mixta separa una parte estadística y una documental; todavía limitada para composiciones complejas.

## Datos e ingesta
- `C13/work/econmemory_030/data/warehouse/economics.sqlite`: copia solo lectura reconstruida de 030. Tabla observations: indicador, ID de serie, periodo, territorio, valor, unidad, frecuencia, base, fuente, estado, método, archivo original.
- `baseline/C10_1/data/chunks.jsonl`: 7.128 fragmentos, cada uno con ID, texto, fuente, título, URL, página, original_path y hashes.
- `C16/catalog.py`: catálogo desde SQL, no whitelist de series; mapeo de familias económicas más coincidencia de definiciones exactas. No se recompone un agregado si no se conocen miembros y ponderaciones.
- `C14/retrieval_v3.py`: BM25 y señales título/encabezado, proyección bilingüe, fusión recíproca. C16 reserva candidatos por necesidad para comparaciones, y conserva C15 para una sola necesidad.
- El runtime NO contiene todos los originales. Procedencia de tablas transcritas indicada; no constituyen una descarga original comprobada. La ingesta histórica heredada no se puede reproducir íntegramente sin originales; inventario en `AUDITORIA.md` del informe y evaluación separada. Ausencia de fuentes no significa error del cálculo, pero limita la certeza externa. No utilizar el corpus como si fuera completo para 1900–actualidad.
- Ficheros de datos de terceros: revisar derechos/licencias antes de subir el corpus y las tablas a un repositorio público. Se recomienda repositorio privado; no se ha creado ni publicado uno.

## Reproducibilidad
El paquete de evaluación separado contiene preguntas de DESARROLLO, trazas, resultados, inventario, pruebas de contratos y scripts. Extraerlo sobre el runtime para repetir `python C16/bank.py`, `python C16/compare.py`, `python C16/document_audit.py`, `python C16/test_controls.py`. No usar preguntas/criterios reservados de Rua para ajustar. No hay respuestas simuladas de Luna. No copiar los resultados esperados al prompt del modelo.
