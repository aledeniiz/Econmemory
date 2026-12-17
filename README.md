# EconMemory — memoria económica verificable

**Proyecto académico · Ingeniería Matemática · Universidad Alfonso X el Sabio**

Asistente conversacional en español para preguntas económicas históricas (1900–actualidad, según cobertura disponible). Utiliza un único LLM, recuperación documental local y un motor matemático reproducible. Si no puede justificar una respuesta, muestra: **«No dispongo de evidencia suficiente para responder»**. Conserva las partes verificadas y sus referencias.

| Indicador | Resultado |
| --- | ---: |
| Observaciones estadísticas | 725.592 |
| Series económicas | 9.914 |
| Fragmentos documentales | 7.906 |
| Fuentes documentales | 177 |
| Utilidad C19, 20 preguntas inéditas internas | 9,25/10 |
| Utilidad C19, 38 preguntas evaluadas | 8,82/10 |
| Pruebas automatizadas C20-UAX | 63/63 |

La evaluación generativa corresponde a C19; C20-UAX incorpora correcciones puntuales comprobadas localmente, no una nueva nota generativa. No es una evaluación externa ni una garantía de cobertura universal.

## Arquitectura

```mermaid
flowchart TD
    Q[Pregunta en español] --> P[LLM único: plan estructurado]
    P --> D[SQLite local + Python Decimal]
    P --> R[Recuperación documental local BM25]
    R --> G[LLM único: afirmaciones y citas]
    D --> V[Validación de cálculo, unidad y periodo]
    G --> V
    V --> A[Respuesta trazable o abstención parcial/total]
    A --> W[Chat web, terminal y exportación Excel]
```

El LLM interpreta y redacta, no sustituye los cálculos deterministas. No se realizan búsquedas web ni consultas a fuentes externas durante una pregunta. El único modelo configurado es `gpt-6-luna` por la API Responses. Configuración de transporte en `baseline/C16/runner.py` y de sesión en `econmemory/session.py`. La clave se recibe de forma oculta o desde `OPENAI_API_KEY`; nunca se envía al navegador.

## Ejecutar la aplicación

1. Clonar este repositorio e instalar Python 3.11–3.12.
2. Obtener del autor el paquete académico **EconMemory_C20_UAX_Entrega.zip**, que se entrega por separado al profesor. El repositorio público contiene código e inventarios, no el corpus íntegro ni bases de terceros cuya redistribución no está comprobada. El script copia únicamente los archivos congelados y verifica sus SHA-256; no requiere descargar fuentes de nuevo.
3. Ejecutar desde la raíz:

```bash
git clone https://github.com/aledeniiz/Econmemory.git
cd Econmemory
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python restaurar_snapshot.py RUTA_AL_PAQUETE/EconMemory_C20_UAX_Entrega.zip
python web_server.py --budget 0.10
```

Abrir **http://127.0.0.1:8765**. Introducir la clave API en el terminal, no en el código. Con `--budget 0` se comprueba la recuperación local sin llamar al modelo; no es una respuesta generativa. El límite de gasto es una estimación con tarifas heredadas, no garantía de facturación. Revisar saldo y tarifas antes de ejecutar.

Para la defensa también está disponible el notebook autónomo **EconMemory_C20_UAX_Autonomo.ipynb**, distribuido por separado: incluye el snapshot y no precisa importar ZIP ni Google Drive. Abrir en Colab, ejecutar todo, introducir la clave y preguntar.

El servidor real funciona en loopback. GitHub Pages puede servir la interfaz estática, pero no ejecutar Python/SQLite. No se expone el backend sin autenticación.

## Organización

| Ruta | Función |
| --- | --- |
| `econmemory/` | Interpretación, recuperación, ejecución cuantitativa, validación y sesiones |
| `web/`, `web_server.py` | Chatbot y servidor local |
| `app.py`, `export.py` | CLI y exportación Excel de cinco respuestas |
| `acquire.py`, `build.py`, `ingest.py` | Construcción e ingesta previa de datos |
| `data/` | Catálogos e inventario; snapshot privado restaurable |
| `baseline/` | Componentes heredados necesarios para la reproducibilidad (no son otros LLM en producción) |
| `tests/` | Pruebas automatizadas, incluidas las del requisito de abstención UAX |
| `docs/` | Arquitectura, metodología, resultados, límites y guion |
| `FREEZE.json` | Huellas de código y datos de la entrega C20-UAX |

## Verificar y defender

Tras restaurar el snapshot:

```bash
python -m pytest -q tests
python test_web_smoke.py
```

Estas pruebas no consumen API. La evaluación C19 obtuvo 9,25/10 en 20 inéditas internas y 8,82/10 en 38. Las 63 pruebas C20-UAX y la integración HTTP fueron ejecutadas localmente. C20-UAX todavía no tiene evaluación generativa propia.

En la demostración, abrir una conversación nueva, preguntar las cinco cuestiones desconocidas del profesor, mostrar citas y cálculos, y usar el botón de Excel. El exportador registra las últimas cinco respuestas de la conversación con estado y referencias; se trasladan a la plantilla oficial si el profesor proporciona una distinta.

- [Documentación técnica y matriz UAX](docs/ENTREGA_UAX.md)
- [Evaluación y limitaciones](docs/RESULTADOS.md)
- [Guion de exposición](docs/GUION_Y_PREGUNTAS.md)
- [Inventario de fuentes](docs/results/sources_inventory.csv)
- [Cobertura documental](docs/results/document_coverage.csv)
- [Metadatos de fuentes](data/sources.json)

## Límites

Cobertura desigual por país, fecha y serie. Algunos originales heredados no están incluidos: se conservan fragmentos, URLs y metadatos. La verificación literal de citas no prueba por sí sola causalidad, y la validación semántica usa el mismo LLM. La API requiere Internet y crédito. Cada pregunta se interpreta independientemente aunque se agrupe en un historial. No se han publicado credenciales ni datos de sesiones, y la distribución de textos de terceros depende de sus permisos.
