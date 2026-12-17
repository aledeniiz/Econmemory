# Arquitectura y decisiones de diseño · C21

C21 es la versión actual de la aplicación de entrega, construida como una capa sobre el motor y snapshot C20-UAX congelados; C20 queda como respaldo. El código de C21 está en [c21/](../c21/). [Diagrama PDF actualizado](EconMemory_Arquitectura.pdf). Las cifras de inventario se mantienen porque C21 no añade fuentes.

## Separación de responsabilidades

```mermaid
flowchart LR
   F["Fuentes oficiales y académicas"] --> I["Ingesta previa"]
   I --> S["SQLite y catálogo"]
   I --> T["Fragmentos con metadatos"]
   Q["Pregunta"] --> L{"Reglas compatibles"}
   L -->|Sí| C
   L -->|No| P["Plan JSON · LLM único · reparación acotada"]
   P --> C["SQLite · cobertura total o parcial · Python Decimal"]
   P --> B["BM25 / filtro de episodio · reintento acotado"]
   S --> C
   T --> B
   B --> G["Síntesis · mismo LLM"]
   G --> V["Verificación"]
   C --> V
   V --> O["Texto, referencias, tablas, Excel"]
```

| Decisión | Justificación | Limitación |
|---|---|---|
| SQLite de solo lectura | Consultas deterministas con metadatos y huellas | En consultas simples C21 puede mostrar los periodos disponibles y declarar los ausentes; no interpola |
| AST cerrado | Impide SQL libre y aritmética no reproducible del modelo | Las operaciones deben existir en el motor y requieren cobertura completa |
| BM25 local y reformulación bilingüe | Recuperación reproducible sin otro LLM ni servicio de búsqueda | Puede perder equivalencias semánticas complejas |
| Filtro temporal | Distingue año de episodio y publicación | Algunos metadatos temporales heredados son incompletos |
| Auditoría con el mismo LLM | Un único modelo en ejecución; preserva afirmaciones válidas | No es una comprobación semántica independiente |
| Abstención parcial | Informa qué se puede demostrar y qué no | Puede haber abstenciones evitables |
| Snapshot congelado | Reproducibilidad y trazabilidad | No actualiza datos durante la consulta |

## Recorrido de una pregunta

1. Las consultas sencillas que encajan con las reglas locales se resuelven directamente en SQLite y Python. Para el resto, el motor pide al LLM un plan JSON con subtareas y, para las cuantitativas, indicadores, entidades, unidad y periodo.
2. Cada subtarea cuantitativa ejecuta las operaciones admitidas en `quant.py`. C21 permite publicar observaciones parciales de una misma definición, sin calcular agregados del intervalo incompleto. La ruta documental conserva `retrieval.py`, añade candidatos compatibles y admite una reformulación acotada si no se verifican afirmaciones.
3. El mismo modelo redacta afirmaciones citadas cuando hay evidencia documental.
4. Se validan referencias literales, compatibilidad del episodio y soporte. Los resultados cuantitativos conservan inputs, unidades y operaciones.
5. Se integra lo verificado, con abstención explícita para la parte sin respaldo. C21 añade síntesis comparativa determinista sobre periodos observados comunes y gráficos conjuntos. La interfaz mantiene el motor C20 congelado como base reproducible.

## Frontera de ejecución

El LLM es `gpt-6-luna` mediante API Responses; no se usa otro LLM ni API documental durante las consultas. La clave permanece en el servidor. La web operativa usa un servidor HTTP individual en loopback: C21 en el puerto 8766 y C20 en el puerto 8765. GitHub contiene el código y los catálogos; los datos congelados se restauran con huellas verificables. La organización del repositorio se separa de las rutas operativas: el restaurador reconstruye el snapshot en `.econmemory-local/` y verifica las huellas SHA-256.

## Validación académica

Leer [matriz UAX](ENTREGA_UAX.md) y [evaluación](../evaluation/README.md). C19 fue evaluado con preguntas inéditas internas; C20-UAX sólo con regresión local. C21 tiene pruebas locales de regresión y funcionamiento, no una evaluación generativa global nueva. No se declara una comparación experimental frente a otros proyectos.
