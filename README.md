<div align="center">

<img src="docs/assets/banner.svg" alt="EconMemory · un siglo de economía, respuestas verificables" width="100%">

**Alejandro Déniz Solana** · Grado en Ingeniería Matemática  
Universidad Alfonso X el Sabio · Aprendizaje Automático · Curso 2026–2027

[Arquitectura](#arquitectura) · [Ejecución](#ejecución-local) · [Evaluación](#evaluación) · [Documentación](#documentación)

</div>

---

## EconMemory C21

**Versión actual de la aplicación para la entrega: C21.** Utiliza un único LLM, `gpt-6-luna`, y el motor y snapshot C20-UAX congelados. C20 es el respaldo, no la versión principal.

Asistente de investigación económica e histórica desde 1900 hasta la actualidad, sujeto a la cobertura real de sus fuentes. **El modelo interpreta y sintetiza; Python calcula; las evidencias permiten contrastar las respuestas.**

| 725.592 | 9.914 | 7.906 | 177 |
|:---:|:---:|:---:|:---:|
| Observaciones estadísticas | Series económicas | Fragmentos documentales | Fuentes documentales |

El snapshot incluye 87 familias de indicadores y 733 identificadores geográficos (países, territorios y agregados). [Consultar el catálogo de conocimiento](data/catalog/README.md).

## Arquitectura

[![Arquitectura de EconMemory C21: ingesta previa, recuperación documental BM25 y ruta cuantitativa SQLite](docs/assets/arquitectura.jpg)](docs/EconMemory_Arquitectura.pdf)

**[PDF de arquitectura C21](docs/EconMemory_Arquitectura.pdf)** · [Decisiones técnicas](docs/ARQUITECTURA.md)

- **Ingesta previa:** adquisición de fuentes, extracción de fragmentos y normalización de series con metadatos de procedencia.
- **Ruta documental:** BM25 local, reformulación bilingüe, filtro temporal, reintento acotado y síntesis con citas. El mismo modelo audita las afirmaciones.
- **Ruta cuantitativa:** las consultas simples compatibles se resuelven sin llamar al modelo. Para las demás, el modelo interpreta un plan JSON; SQLite comprueba la cobertura y C21 conserva las observaciones parciales sin interpolar; Python ejecuta operaciones sobre datos completos con `Decimal` y sintetiza periodos comunes.
- **Abstención:** se identifica explícitamente lo que no se puede justificar. No hay búsqueda web ni APIs de recuperación durante las consultas.

Único LLM: **`gpt-6-luna`**. El control de citas literal y la auditoría con el mismo modelo no garantizan la exactitud semántica absoluta.

## Versión actual: C21

C21 conserva C20-UAX y el snapshot congelado. Añade cobertura parcial explícita, síntesis comparativa determinista, recuperación documental reforzada y planificación menos restrictiva. Se ejecuta con [INICIAR_C21.cmd](INICIAR_C21.cmd) tras restaurar el snapshot, en el puerto local 8766 y con historial independiente. [Implementación y límites de C21](c21/README.md).

## Ejecución local

El chatbot incluye historial, modo claro/oscuro, tablas, gráficos, referencias desplegables y exportación de las cinco respuestas a Excel. C21 se ejecuta en el ordenador del autor, en `http://127.0.0.1:8766`; C20 (puerto 8765) permanece como respaldo.

| Componente | Código |
|---|---|
| Aplicación C21: interfaz web | [c21/web/](c21/web/) |
| Aplicación C21: servidor y planificación | [c21/server.py](c21/server.py) · [c21/core.py](c21/core.py) |
| Cobertura parcial y síntesis determinista C21 | [c21/coverage.py](c21/coverage.py) |
| Motor base C20 congelado y compartido | [econmemory/](econmemory/) |
| Interfaz y servidor C20 de respaldo | [local_web/](local_web/) · [scripts/runtime/](scripts/runtime/) |
| Ingesta y normalización | [scripts/ingesta/](scripts/ingesta/) |

### Reproducir con el snapshot privado

Requisitos: Python 3.11–3.12 y el paquete autorizado `EconMemory_C20_UAX_Entrega.zip`. GitHub contiene el código y los inventarios públicos; el corpus y las observaciones completas se distribuyen por separado, sin publicar credenciales ni originales con derechos no comprobados.

Desde la raíz del repositorio:

```bash
python -m venv .venv
```

Instalar dependencias (Windows):

```bat
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\restaurar_snapshot.py "RUTA\EconMemory_C20_UAX_Entrega.zip"
```

El restaurador verifica las 403 huellas de [FREEZE.json](FREEZE.json) y coloca los archivos en `.econmemory-local/`, que no se publica. Después, abrir **[INICIAR_C21.cmd](INICIAR_C21.cmd)** con doble clic. Para la versión congelada C20, abrir [INICIAR_C20_RESPALDO.cmd](INICIAR_C20_RESPALDO.cmd). Introducir la clave API en la ventana de inicio; si se deja vacía, sólo están disponibles las consultas compatibles con la ruta local y la recuperación de candidatos.

En Linux/macOS, el procedimiento equivalente es:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/restaurar_snapshot.py "/ruta/EconMemory_C20_UAX_Entrega.zip"
mkdir -p .econmemory-local/c21
cp -R c21/. .econmemory-local/c21/
cd .econmemory-local
../.venv/bin/python -m c21.server
```

La instalación local ya preparada en el ordenador del autor no requiere volver a restaurar el corpus. La clave API nunca se incluye en GitHub.

## Evaluación

| Evidencia | Resultado | Alcance |
|---|---:|---|
| **C21 · versión actual** | **Contratos locales superados; ensayos manuales** | Sin nueva puntuación generativa global |
| C19 · 20 inéditas | **9,25/10** | Rúbrica interna de utilidad |
| C19 · 38 preguntas | **8,82/10** | Regresión e inéditas |
| C18 → C19 · 18 preguntas comunes | **7,22 → 8,33** | Comparación emparejada |
| C20-UAX · pruebas locales | **63/63** | Sin llamadas API nuevas |

C19 verificó 134/134 citas textuales; una rúbrica más estricta de coherencia en las 20 inéditas produce 8,00/10. Las cohortes distintas no son directamente comparables. C20 no tiene una nueva calificación generativa. C21 superó [pruebas locales de regresión, cobertura parcial, síntesis comparativa, HTTP y Excel](evaluation/pruebas_c21.md); el autor realizó comprobaciones manuales con el LLM. No se le atribuye una puntuación generativa global. [Resultados, métricas y límites](docs/RESULTADOS.md) · [Pruebas reproducibles](tests/).

## Estructura del proyecto

```text
EconMemory/
├── c21/                 Aplicación actual: servidor, recuperación, cobertura e interfaz
├── baseline/            Dependencias históricas necesarias del motor
├── data/                Catálogos e inventario de fuentes
├── docs/                Arquitectura, memoria y defensa
├── econmemory/          Motor base C20 congelado (compartido por C21)
├── evaluation/          Métricas y resultados de pruebas
├── local_web/           Interfaz C20 de respaldo
├── scripts/             Ingesta, runtime, restauración y auditoría
├── tests/               Regresiones y contrato académico
├── .gitignore
├── FREEZE.json          Manifiesto del snapshot original
├── INICIAR_C21.cmd      Lanzador principal de Windows
├── INICIAR_C20_RESPALDO.cmd  Lanzador de respaldo C20
├── README.md
└── requirements.txt
```

La estructura pública agrupa el código auxiliar sin cambiar sus bytes congelados. El restaurador conserva automáticamente las rutas operativas originales en la instalación privada.

## Documentación

| Documento | Contenido |
|---|---|
| [Guía de defensa UAX](docs/DEFENSA_UAX.md) | Cinco minutos de presentación, trazabilidad y demostración |
| [Arquitectura técnica](docs/ARQUITECTURA.md) | Procesos y justificación de decisiones |
| [Entrega UAX](docs/ENTREGA_UAX.md) | Matriz de requisitos académicos |
| [Catálogo de datos](data/catalog/README.md) | Cobertura y fuentes |
| [Evaluación](evaluation/README.md) | Métricas históricas y pruebas de la versión actual C21 |
| [Bitácora de evolución](docs/BITACORA.md) | Desarrollo y cambios del motor |
| [Guion de preguntas](docs/GUION_Y_PREGUNTAS.md) | Preparación técnica de la exposición |

**Limitaciones:** cobertura desigual por indicador, territorio y periodo; algunos originales históricos no están incluidos; auditoría semántica no independiente; la generación requiere conectividad y crédito de la API. El control presupuestario es estimativo. Las cinco respuestas de la defensa deben obtenerse en directo, sin simulación.

---

<div align="center">

**EconMemory C21 · UAX · 2026–2027**

</div>
