<div align="center">

# EconMemory

### Un siglo de economía. Respuestas que se pueden comprobar.

**Asistente de investigación económica · Aprendizaje Automático · UAX**

![Versión](https://img.shields.io/badge/versi%C3%B3n-C20--UAX-164b3a)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB)
![SQLite](https://img.shields.io/badge/datos-SQLite-24546b)
![Validación](https://img.shields.io/badge/pruebas%20locales-63%2F63-287a53)

[Inicio rápido](#inicio-rápido) · [Arquitectura](#arquitectura) · [Estructura](#estructura-del-repositorio) · [Evaluación](#evaluación) · [Documentación](#documentación)

</div>

---

## El problema

¿Cómo responder preguntas económicas desde 1900 hasta la actualidad sin inventar cifras, mezclar unidades o atribuir hechos a fuentes que no los sustentan?

EconMemory combina **recuperación documental local, interpretación con un único modelo lingüístico y cálculos deterministas**. Una respuesta histórica aporta referencias verificables; una respuesta cuantitativa permite reconstruir la operación a partir de sus observaciones. Si la evidencia no alcanza, distingue lo demostrado de lo desconocido.

> No dispongo de evidencia suficiente para responder.

<div align="center">

| 725.592 | 9.914 | 7.906 | 177 |
|:---:|:---:|:---:|:---:|
| Observaciones estadísticas | Series económicas | Fragmentos documentales | Fuentes documentales |

</div>

La cobertura se distribuye entre 87 familias de indicadores y 733 identificadores de territorios y agregados. Consulta el [catálogo generado desde el snapshot](data/catalog/README.md).

## Arquitectura

```mermaid
flowchart TD
    Q["Pregunta en lenguaje natural"] --> P["Plan estructurado · único LLM"]
    P -->|Cuantitativa| SQL["SQLite<br/>Series y metadatos"]
    P -->|Histórica| R["BM25 local<br/>Búsqueda y reranking"]
    SQL --> M["Python Decimal<br/>AST cerrado"]
    R --> G["Síntesis documental<br/>mismo LLM"]
    G --> V["Validación de citas, episodio y soporte"]
    M --> V
    V --> A["Respuesta respaldada<br/>o abstención explícita"]
    A --> X["Chat web · CLI · Excel"]
```

| Componente | Diseño |
|---|---|
| **Interpretación** | Plan JSON de tareas, indicadores, periodos y operaciones. |
| **Recuperación** | BM25 local, reformulación bilingüe, selección contextual y compatibilidad temporal. |
| **Cálculo** | Árbol de operaciones permitido; datos SQLite de solo lectura y aritmética reproducible. |
| **Generación** | Exclusivamente el LLM `gpt-6-luna`; no se usa otro modelo lingüístico. |
| **Verificación** | Comprobación literal de referencias, cálculos, fechas y auditoría semántica con el mismo LLM. |
| **Abstención** | Se conserva únicamente la parte respaldada; las limitaciones se explicitan. |

Los datos se descargan previamente. Durante la consulta no se utiliza ninguna API externa de recuperación de información. [Diseño y decisiones técnicas →](docs/ARQUITECTURA.md)

## EconMemory Studio · aplicación de defensa

Nueva interfaz conversacional con modo claro y oscuro, historial, referencias desplegables, gráficos, operaciones y exportación Excel. Utiliza el motor C20-UAX **sin modificarlo**.

- **Windows:** extraer el paquete privado `EconMemory_Studio_UAX.zip` y abrir `INICIAR_ECONMEMORY.cmd`. Elegir local u online e introducir las credenciales en el terminal.
- **Modo online:** túnel HTTPS temporal de Cloudflare hacia el servidor Python del autor, sin publicar la base de conocimiento ni las claves. El ordenador anfitrión debe permanecer encendido. Sin cuota de alojamiento adicional; no es un servicio permanente.
- **Modo local:** abrir `http://127.0.0.1:8766` después de arrancar el servidor.
- **Detener:** Ctrl+C en el terminal.

[Guía de administración y despliegue →](docs/DESPLIEGUE_STUDIO.md). La prueba HTTP local de Studio pasó sin llamadas de pago. La verificación pública desde navegador está pendiente en el anfitrión de la defensa.

## Inicio rápido

### Opción A · Google Colab

El notebook autónomo de la entrega académica, **EconMemory_C20_UAX_Autonomo.ipynb**, incorpora la base normalizada. Se distribuye por separado con el material privado: abrir en Colab, ejecutar todo, introducir la clave API en el campo oculto y preguntar. No necesita importar un ZIP.

### Opción B · Chat web local

Python 3.11 o 3.12. Obtener del autor el archivo de entrega **EconMemory_C20_UAX_Entrega.zip**: el repositorio público contiene código y catálogos, no los corpus íntegros o bases de terceros cuya redistribución no está comprobada.

```bash
git clone https://github.com/aledeniiz/Econmemory.git
cd Econmemory
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python restaurar_snapshot.py RUTA_AL_PAQUETE/EconMemory_C20_UAX_Entrega.zip
python web_server.py --budget 0.10
```

Abrir **http://127.0.0.1:8765**. El servidor solicita la clave en el terminal o emplea `OPENAI_API_KEY`; nunca se almacena en el frontend. El presupuesto es una estimación de sesión basada en tarifas heredadas, no garantía de facturación. Comprobar tarifas y saldo antes de la ejecución.

La restauración comprueba las huellas SHA-256 del snapshot, sin volver a descargar fuentes. Con `--budget 0` se puede ensayar la recuperación local, pero no se obtiene una respuesta generativa.

| En la aplicación | Qué permite |
|---|---|
| Conversación | Preguntas económicas independientes agrupadas en un historial. |
| Evidencias | Referencias, fragmentos originales disponibles y limitaciones. |
| Datos | Tablas, gráficos y desglose de operaciones. |
| Defensa | Exportación a Excel de las cinco últimas respuestas de la conversación. |

El servidor operativo escucha únicamente en el propio ordenador. GitHub Pages puede servir archivos estáticos pero no ejecutar Python y SQLite. Studio permite abrir un acceso temporal protegido desde el ordenador anfitrión; no existe un backend permanente publicado.

## Estructura del repositorio

```text
Econmemory/
├── econmemory/                     Motor de producción
│   ├── engine.py                   Planificación, enrutamiento y respuesta
│   ├── catalog_prompt.py           Catálogo compacto para el intérprete
│   ├── plan_refine.py              Normalización del plan cuantitativo
│   ├── final_patch.py              Correcciones puntuales C20
│   ├── quant.py                    AST de operaciones, SQLite y Decimal
│   ├── retrieval.py                BM25 local, ranking y filtro temporal
│   ├── targeted.py                 Recuperación adicional y contraste
│   └── session.py                  Modelo único, presupuesto y registro
│
├── data/                           Conocimiento económico
│   ├── catalog/                    Inventarios públicos del snapshot
│   │   ├── indicadores.csv         Definiciones, unidades y cobertura
│   │   ├── territorios.csv         Identificadores y familias disponibles
│   │   ├── documentos.csv          Fuentes, URL e inventario de fragmentos
│   │   └── resumen.json            Recuentos y procedencia
│   ├── sources.json                Registro de descargas y metadatos
│   ├── countries.json              Catálogo de países
│   ├── geographies.json            Regiones y agregados
│   ├── iso_names_es.json           Nombres en español
│   ├── txt_manifest.json           Huellas de textos
│   ├── legacy_originals.json       Registro de originales recuperados
│   ├── raw/                        Originales (entrega privada)
│   ├── text/                       Textos procesados (entrega privada)
│   ├── economics.sqlite            Series y observaciones (entrega privada)
│   └── chunks.jsonl                Fragmentos indexados (entrega privada)
│
├── studio/                         Interfaz premium y autenticación
├── studio_server.py                 Servidor autenticado e integración C20
├── iniciar_studio.py                Lanzador local y túnel temporal
├── INICIAR_ECONMEMORY.cmd           Inicio asistido para Windows
├── web/                            Interfaz conversacional anterior
│   ├── index.html                   Estructura del chat
│   ├── style.css                    Estilo y responsive
│   └── app.js                       Historial, citas, gráficos y exportación
│
├── evaluation/                     Evidencia experimental C19 y C20-UAX
│   ├── c19_casos.csv                Resultados por ID, sin textos privados
│   ├── c19_categorias.csv           Utilidad por tipo de pregunta
│   ├── c19_metricas.json            Métricas agregadas y coste
│   └── pruebas_c20.md               Pruebas ejecutadas y alcance
│
├── docs/                           Memoria técnica y entrega académica
│   ├── ARQUITECTURA.md              Diseño, flujo y decisiones
│   ├── BITACORA.md                  Evolución y experimentos
│   ├── ENTREGA_UAX.md               Matriz de requisitos del profesor
│   ├── RESULTADOS.md                Evaluación y limitaciones
│   ├── GUION_Y_PREGUNTAS.md          Preparación de la defensa
│   └── results/                    Inventarios históricos de construcción
│
├── scripts/                        Utilidades de auditoría reproducible
│   ├── generar_catalogos.py        Reconstruye inventarios desde SQLite
│   └── resumir_evaluacion.py        Publica métricas sin textos de prueba
│
├── tests/                          Pruebas sin llamadas de pago
│   ├── test_core.py                 Motor, cálculos, evidencia e ingesta
│   ├── test_c18_patch.py            Regresión de mejoras C18
│   ├── test_c19_patch.py            Recuperación y contraste C19
│   ├── test_c20_patch.py            Correcciones puntuales C20
│   └── test_uax_contract.py         Abstención y exportación exigidas
├── baseline/                       Componentes heredados necesarios
│   └── C16/runner.py                Transporte y configuración del único LLM
├── acquire.py                      Descarga previa de fuentes
├── build.py                        Normalización y construcción del almacén
├── ingest.py                       Ingesta PDF, TXT, CSV, Excel y SQLite
├── add_target_sources.py           Incorporación de fuentes adicionales
├── inventory_report.py             Inventario de construcción
├── restaurar_snapshot.py           Restauración y verificación SHA-256
├── app.py                          Asistente por terminal
├── web_server.py                   Servidor HTTP local
├── export.py                       Exportación de cinco respuestas a Excel
├── test_web_smoke.py               Integración HTTP sin API de pago
├── FREEZE.json                     Huellas del motor y datos congelados
├── requirements.txt               Dependencias Python
└── .gitignore                      Exclusiones Python, secretos y datos
```

Las rutas del motor congelado se conservan para que el mismo snapshot funcione con el notebook, el CLI y la web. Los datos no versionados se restauran desde la entrega académica; no son directorios vacíos ni se simulan respuestas.

## Evaluación

<div align="center">

**9,25 / 10** en 20 preguntas inéditas de C19  
**8,82 / 10** en 38 preguntas de C19 · **134 / 134** citas literales comprobadas

</div>

| Versión | Evaluación interna | Utilidad /10 |
|---|---:|---:|
| C16 | Simulacro provisional | 4,05 |
| C17 | 61 preguntas | 6,07 |
| C18 | 12 inéditas | 7,92 |
| C19 | 20 inéditas | **9,25** |
| C19 | 38 preguntas | **8,82** |
| C20-UAX | 63 pruebas locales | Sin nota generativa nueva |

En las **mismas 18 preguntas**, C18 obtuvo 7,22/10 y C19 8,33/10. Las otras muestras son distintas, por lo que las puntuaciones no son directamente comparables. Los resultados son evaluaciones internas, no una calificación externa.

Los archivos de [evaluation/](evaluation/README.md) permiten recalcular los resultados sin publicar los enunciados, las respuestas o las citas íntegramente. La auditoría más estricta de coherencia en las 20 inéditas de C19 da 8,00/10. La revisión C20-UAX no consumió llamadas de pago.

### Pruebas locales

Después de restaurar los datos:

```bash
python -m pytest -q tests
python test_web_smoke.py
```

63 pruebas superadas y verificación HTTP del backend con recuperación local, persistencia, rechazo de origen ajeno y exportación Excel. No se afirma que estas pruebas demuestren precisión generativa absoluta.

## Documentación

| Documento | Contenido |
|---|---|
| [Arquitectura](docs/ARQUITECTURA.md) | Componentes, contratos y decisiones técnicas |
| [Bitácora](docs/BITACORA.md) | Evolución, experimentos y cierre |
| [Entrega UAX](docs/ENTREGA_UAX.md) | Requisitos, metodología y procedimiento |
| [Catálogo](data/catalog/README.md) | Inventarios y diccionario de datos |
| [Evaluación](evaluation/README.md) | Métricas, resultados por categoría y pruebas |
| [Resultados](docs/RESULTADOS.md) | Comparabilidad, coste y limitaciones |
| [Guion](docs/GUION_Y_PREGUNTAS.md) | Exposición de cinco minutos y preguntas técnicas |

## Limitaciones

Cobertura desigual según territorio, indicador y fecha; originales históricos parcialmente ausentes; auditoría semántica no independiente; dependencia de disponibilidad y crédito del modelo API. Las fuentes citadas tienen URL registrada, pero la coincidencia literal no demuestra causalidad por sí sola. C20-UAX está congelado tras pruebas locales: sigue pendiente una prueba generativa final y las cinco preguntas reales del profesor.

---

<div align="center">

**EconMemory · Ingeniería Matemática · Universidad Alfonso X el Sabio**

Memoria económica basada en evidencias, no en intuiciones.

</div>
