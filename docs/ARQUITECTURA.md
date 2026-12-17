# Arquitectura y decisiones de diseño

## Separación de responsabilidades

```mermaid
flowchart LR
   F["Fuentes oficiales y académicas"] --> I["Ingesta previa"]
   I --> S["SQLite y catálogo"]
   I --> T["Fragmentos con metadatos"]
   Q["Pregunta"] --> L{"Reglas compatibles"}
   L -->|Sí| C
   L -->|No| P["Plan JSON · LLM único"]
   P --> C["Cálculo Python / SQLite"]
   P --> B["BM25 / filtro de episodio"]
   S --> C
   T --> B
   B --> G["Síntesis · mismo LLM"]
   G --> V["Verificación"]
   C --> V
   V --> O["Texto, referencias, tablas, Excel"]
```

| Decisión | Justificación | Limitación |
|---|---|---|
| SQLite de solo lectura | Consultas deterministas con metadatos y huellas | Sin inferir datos faltantes |
| AST cerrado | Impide SQL libre y aritmética no reproducible del modelo | Las operaciones deben existir en el motor |
| BM25 local y reformulación bilingüe | Recuperación reproducible sin otro LLM ni servicio de búsqueda | Puede perder equivalencias semánticas complejas |
| Filtro temporal | Distingue año de episodio y publicación | Algunos metadatos temporales heredados son incompletos |
| Auditoría con el mismo LLM | Un único modelo en ejecución; preserva afirmaciones válidas | No es una comprobación semántica independiente |
| Abstención parcial | Informa qué se puede demostrar y qué no | Puede haber abstenciones evitables |
| Snapshot congelado | Reproducibilidad y trazabilidad | No actualiza datos durante la consulta |

## Recorrido de una pregunta

1. Las consultas sencillas que encajan con las reglas locales se resuelven directamente en SQLite y Python. Para el resto, el motor pide al LLM un plan JSON con subtareas y, para las cuantitativas, indicadores, entidades, unidad y periodo.
2. Cada subtarea cuantitativa ejecuta las operaciones admitidas en `quant.py`; cada subtarea documental recupera fragmentos mediante `retrieval.py`.
3. El mismo modelo redacta afirmaciones citadas cuando hay evidencia documental.
4. Se validan referencias literales, compatibilidad del episodio y soporte. Los resultados cuantitativos conservan inputs, unidades y operaciones.
5. Se integra lo verificado, con abstención explícita para la parte sin respaldo. La interfaz local usa el motor congelado.

## Frontera de ejecución

El LLM es `gpt-6-luna` mediante API Responses; no se usa otro LLM ni API documental durante las consultas. La clave permanece en el servidor. La web operativa usa un servidor HTTP individual en loopback. GitHub contiene el código y los catálogos; los datos congelados se restauran con huellas verificables. La organización del repositorio se separa de las rutas operativas: el restaurador reconstruye el snapshot en `.econmemory-local/` y verifica las huellas SHA-256.

## Validación académica

Leer [matriz UAX](ENTREGA_UAX.md) y [evaluación](../evaluation/README.md). C19 fue evaluado con preguntas inéditas internas; C20-UAX sólo con regresión local. No se declara una comparación experimental frente a otros proyectos.
