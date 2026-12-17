# Evaluación histórica y pruebas de C21

**Versión actual:** C21. Los resultados numéricos de utilidad que siguen corresponden a C19, no a C21.

El banco C19 consta de 18 casos de regresión y 20 preguntas inéditas. C20-UAX modifica el contrato de presentación/abstención y tres fallos puntuales del motor, sin repetir la evaluación generativa.

- [c19_casos.csv](c19_casos.csv): 38 resultados por ID, cohorte, categoría, puntuación, coste, latencia, citas y estado. Se omiten preguntas, respuestas, citas originales y criterios privados.
- [c19_categorias.csv](c19_categorias.csv): resultados agregados por categoría.
- [c19_metricas.json](c19_metricas.json): cálculo reproducible de utilidad, comparación emparejada y cifras verificadas.
- [pruebas_c21.md](pruebas_c21.md): pruebas específicas de la versión actual C21.
- [pruebas_c20.md](pruebas_c20.md): pruebas locales de la base congelada C20-UAX.

## Resultados C19 por categoría, 38 preguntas

| Categoría | n | Utilidad /10 |
|---|---:|---:|
| Histórica | 8 | 8,13 |
| Comparación histórica | 5 | 10,00 |
| Evidencia insuficiente | 4 | 10,00 |
| Mixta | 4 | 8,75 |
| Cuantitativa | 10 | 10,00 |
| Comparación cuantitativa | 7 | 6,43 |

El resultado de las comparaciones cuantitativas sigue siendo una limitación. No se sustituye por puntuaciones de pruebas unitarias. La evaluación más estricta de coherencia de las 20 inéditas registra 8,00/10 (revisión documentada en [resultados](../docs/RESULTADOS.md)).

## Reproducibilidad

```bash
python scripts/resumir_evaluacion.py RUTA_AL_CSV_PRIVADO
```

Utiliza el CSV de calificación real C19 de 38 casos que se distribuye en el material académico. Los precios son estimaciones registradas con tarifas heredadas. No se utilizan estos criterios durante las preguntas del chatbot.
