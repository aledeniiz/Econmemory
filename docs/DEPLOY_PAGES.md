# GitHub Pages + backend Python
Frontend: https://aledeniiz.github.io/Econmemory/ (rama gh-pages, verificada).
El backend PagesHandler usa el motor C20-UAX sin alterarlo, con origen CORS exacto y token en memoria del navegador; no se usan cookies de terceros.
Configurar un servicio de Python en un alojamiento autorizado con runtime privado (econmemory, baseline/C16 y data/economics.sqlite, data/chunks.jsonl, data/iso_names_es.json y metadatos necesarios del snapshot). No publicar el corpus en GitHub público. En Render, usar un repositorio privado o aprovisionamiento seguro del snapshot, no URL pública con datos.
Arranque: python pages_backend.py. Variables exclusivamente del servidor: ECONMEMORY_USER, ECONMEMORY_PASSWORD (12 caracteres mínimo), OPENAI_API_KEY, ECONMEMORY_BUDGET (por defecto 0: no consumo), ECONMEMORY_MAX_QUERIES (12), RENDER_EXTERNAL_HOSTNAME (automática en Render), PORT.
El presupuesto local estimado y el contador se guardan en ECONMEMORY_SESSION. Render Free tiene disco efímero: un reinicio podría reiniciar el contador. No tratarlo como límite de facturación de la API; usar control de gasto persistente antes de habilitar una demo de pago.
Al verificar un backend HTTPS, configurar su origen en gh-pages/config.js. No introducir la clave OpenAI en ningún archivo público.
Prueba HTTP local con CORS, token, rechazo de origen, cuota, consulta real de recuperación sin API, Excel y logout: 1/1. Pico medido en una recuperación histórica (dos índices): 256,1 MiB; no equivale a carga máxima de producción. Render Free todavía no verificado.
