# Catálogo de conocimiento

Estos archivos son **metadatos derivados del snapshot C20-UAX compartido por C21**; no contienen las observaciones individuales ni los fragmentos de texto. Fueron generados desde SQLite y el corpus real, no estimados.

| Archivo | Granularidad | Campos |
|---|---|---|
| [indicadores.csv](indicadores.csv) | dataset, familia, unidad, frecuencia | series, territorios, observaciones, primer y último periodo |
| [territorios.csv](territorios.csv) | identificador geográfico y nombre | número de series y familias |
| [documentos.csv](documentos.csv) | fuente documental | título, URL, idiomas, fragmentos y procedencia |
| [resumen.json](resumen.json) | conjunto completo | recuentos y estado de procedencia |

733 identificadores incluyen países, regiones, agregados y ámbitos específicos; no equivalen a 733 países. Los extremos de periodo son cobertura observada, no garantía de continuidad. El inventario de [fuentes originales](../sources.json) conserva las URLs de adquisición y metadatos. Los datos originales y normalizados se distribuyen en el paquete privado de la entrega.

## Regenerar
Desde la raíz, tras restaurar el snapshot:
```bash
python scripts/generar_catalogos.py
```

Los archivos de `docs/results/` son inventarios históricos de construcción; los de esta carpeta cuentan directamente el snapshot C20-UAX. El restaurador reconstruye las rutas operativas originales en `.econmemory-local/`, de forma que el motor congelado no cambia.
