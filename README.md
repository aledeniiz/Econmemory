<div align="center">

<img src="docs/assets/banner.svg" alt="EconMemory · un siglo de economía, respuestas verificables" width="100%">

**Alejandro Déniz Solana** · Grado en Ingeniería Matemática  
Universidad Alfonso X el Sabio · Aprendizaje Automático · Curso 2026–2027

[Arquitectura](#arquitectura) · [Aplicación](#aplicación-local) · [Evaluación](#evaluación) · [Código y documentación](#estructura-del-proyecto)

</div>

---

## ¿Qué es EconMemory?

Un asistente de investigación sobre historia y datos económicos desde 1900 hasta la actualidad, **según la cobertura real de sus fuentes**. El objetivo es que cada respuesta pueda contrastarse: el modelo interpreta y sintetiza; Python calcula con observaciones reales; el sistema publica las evidencias disponibles o se abstiene.

| 725.592 | 9.914 | 7.906 | 177 |
|:---:|:---:|:---:|:---:|
| Observaciones estadísticas | Series económicas | Fragmentos documentales | Fuentes documentales |

El snapshot incluye **87 familias de indicadores y 733 identificadores de territorios y agregados**. [Consultar catálogo y procedencia](data/catalog/README.md).

**[Guía de defensa, trazabilidad y pruebas del anexo](docs/DEFENSA_UAX.md)**

Las consultas simples y series compatibles pasan directamente a Python y SQLite. Las demás siguen el plan del modelo.

## Arquitectura

[![Arquitectura de EconMemory: ingesta previa, recuperación documental BM25 y ruta cuantitativa SQLite](docs/assets/arquitectura.jpg)](docs/EconMemory_Arquitectura.pdf)

**[Abrir PDF de arquitectura (A4 horizontal, una página)](docs/EconMemory_Arquitectura.pdf)** · [Descripción técnica](docs/ARQUITECTURA.md) · [Ver flujo animado](docs/assets/arquitectura.gif)

> Referencia de inspiración visual: [Marta Navarro — caso-rag-IA](https://github.com/martanavarroguil5/caso-rag-IA/blob/main/docs/img/arquitectura_rag.gif), por la separación entre ingesta y consulta. Diagramación, rutas y datos representados adaptados a la arquitectura real de EconMemory.

El RAG tiene dos rutas complementarias:

- **Documental:** recuperación BM25 local, reformulación bilingüe, ranking y filtro por episodio. Un único LLM redacta afirmaciones citadas y audita su soporte.
- **Cuantitativa:** el mismo LLM propone un plan JSON; SQLite comprueba la cobertura y Python ejecuta operaciones de un AST cerrado mediante aritmética `Decimal`. No se delegan los cálculos al texto generativo.
- **Validación y abstención:** las referencias, periodos y magnitudes deben corresponder a la evidencia. La parte no sustentada se omite o identifica explícitamente.

El modelo congelado es `gpt-6-luna`. El corpus y los cálculos son locales: durante las consultas no se utilizan APIs de fuentes económicas ni buscadores externos.

## Aplicación local

La interfaz definitiva se ejecuta en el navegador del autor durante la defensa. Incluye historial de conversaciones, modo claro/oscuro, referencias desplegables, tablas, gráficos, operaciones y exportación de las cinco respuestas a Excel. El servidor escucha en `127.0.0.1:8765`.

| Acceso | Archivo |
|---|---|
| Interfaz HTML, CSS y JavaScript | [local_web/](local_web/) |
| Backend HTTP local | [local_server.py](local_server.py) |
| Consulta directa e integración C20 | [uax.py](uax.py) |
| Lanzador Windows del proyecto | [INICIAR_LOCAL.cmd](INICIAR_LOCAL.cmd) |

### Demostración académica

La ejecución real y las preguntas de evaluación se realizan **en el ordenador del autor**, con una credencial API privada. GitHub contiene el código revisable, los catálogos y la documentación; no se publica la API ni hay un backend de pago accesible desde internet.

El instalador privado `EconMemory_Instalador.pyz` contiene el snapshot exacto y el lanzador local original. Para reproducir desde este repositorio con acceso autorizado al snapshot:

```bash
git clone https://github.com/aledeniiz/Econmemory.git
cd Econmemory
python -m venv .venv
# Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
# Linux/macOS: .venv/bin/python -m pip install -r requirements.txt
python restaurar_snapshot.py RUTA/EconMemory_C20_UAX_Entrega.zip
```

En Windows, ejecutar `INICIAR_LOCAL.cmd`; en Linux/macOS, ejecutar `python uax.py` desde el entorno virtual. El lanzador solicita la clave en el equipo del autor. La alternativa sin API, `python local_server.py --offline`, recupera candidatos reales pero no elabora una respuesta generativa.

El snapshot completo (fuentes originales, SQLite y fragmentos) se distribuye de forma privada porque no se han comprobado todos los derechos de redistribución. `FREEZE.json` permite comprobar sus huellas SHA-256. El repositorio **no simula respuestas ni publica credenciales**.

## Evaluación

| Evidencia | Resultado | Alcance |
|---|---:|---|
| C19 · 20 preguntas inéditas | **9,25 / 10** | Rúbrica interna de utilidad |
| C19 · 38 preguntas | **8,82 / 10** | 18 regresión y 20 inéditas |
| C18 → C19 · mismas 18 preguntas | **7,22 → 8,33** | Comparación emparejada |
| C20-UAX · pruebas locales | **63 / 63** | Sin nuevas llamadas de pago |

C19 verificó 134/134 citas textuales; una rúbrica más estricta de coherencia en las 20 inéditas produce 8,00/10. Las evaluaciones no equivalen a una nota externa y las muestras distintas no son directamente comparables. C20-UAX conserva el motor y la base de conocimiento; no se le atribuye una nueva puntuación generativa.

[Resultados y limitaciones](docs/RESULTADOS.md) · [Registros y métricas](evaluation/README.md) · [Bitácora de evolución](docs/BITACORA.md)

## Estructura del proyecto

```text
Econmemory/
├── econmemory/          Motor: interpretación, recuperación, cálculo y validación
├── local_web/           Interfaz definitiva (HTML/CSS/JS)
├── data/
│   └── catalog/         Inventarios de fuentes y cobertura
├── evaluation/          Evaluación C19 y pruebas C20-UAX
├── docs/                Arquitectura, memoria, resultados y defensa
│   ├── assets/           Banner y vista previa del esquema
│   └── EconMemory_Arquitectura.pdf
├── scripts/             Utilidades de auditoría
├── tests/               Regresiones y contrato académico
├── baseline/            Componentes heredados necesarios
├── local_server.py      Backend local
├── local_launcher.py    Arranque y diagnóstico de conexión
├── INICIAR_LOCAL.cmd    Lanzador Windows
├── restaurar_snapshot.py
├── requirements.txt
└── FREEZE.json
```

El historial del repositorio conserva prototipos previos (`web/`, `studio/` y experimentos de despliegue). Para la entrega se utiliza exclusivamente la versión **local**.

## Documentación

| Documento | Contenido |
|---|---|
| [PDF de arquitectura](docs/EconMemory_Arquitectura.pdf) | Diagrama visual del RAG híbrido en una página |
| [Arquitectura técnica](docs/ARQUITECTURA.md) | Componentes y contratos |
| [Entrega UAX](docs/ENTREGA_UAX.md) | Requisitos académicos |
| [Catálogo de datos](data/catalog/README.md) | Inventarios, indicadores y fuentes |
| [Evaluación](evaluation/README.md) | Métricas y pruebas verificables |
| [Guion de defensa](docs/GUION_Y_PREGUNTAS.md) | Exposición y preguntas técnicas |

### Limitaciones

Cobertura desigual por país, fecha y serie; originales históricos parcialmente ausentes; auditoría semántica realizada con el mismo LLM, no independiente. La coincidencia literal de una cita no garantiza causalidad. La ejecución generativa depende de la disponibilidad y crédito del modelo; el control presupuestario local es estimativo.

---

<div align="center">

**EconMemory · UAX · 2026–2027**

Memoria económica basada en evidencias, no en intuiciones.

</div>
