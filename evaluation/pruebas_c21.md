# Evidencia de ejecución local C21

**Versión actual de la aplicación:** C21. **LLM:** `gpt-6-luna`. **Base de datos y motor:** snapshot C20-UAX congelado.

Durante el desarrollo de C21 se ejecutó la prueba de contratos sobre el snapshot real. Se comprobó:

| Área | Evidencia |
|---|---|
| Regresión de consultas completas | Coincidencia de filas y metadatos con el motor congelado |
| Cobertura parcial | Se publican solo observaciones existentes de una misma definición; se explicitan los periodos ausentes |
| Seguridad del cálculo | Rechazo de operaciones sobre intervalos incompletos y consultas inválidas |
| Plan de pregunta compuesta | Serie y extremo conservados en el AST explícito de prueba |
| Comparaciones | Síntesis determinista y metadatos para gráfico conjunto |
| Recuperación | Candidatos documentales reales; no se simula la respuesta del LLM |
| Web | HTTP, historial independiente, español y descarga Excel |
| Integridad | 403 huellas de C20 comprobadas |
| API | 0 llamadas durante las pruebas locales automatizadas |

El autor realizó después consultas manuales con su API, incluyendo una respuesta documental parcial con citas sobre 1929. Son comprobaciones de funcionamiento, no un banco de evaluación estadístico ni una garantía de cobertura universal.

## Reproducir

Con el snapshot restaurado y C21 copiado al runtime (al ejecutar [INICIAR_C21.cmd](../INICIAR_C21.cmd)), desde `.econmemory-local/` y con el entorno Python activo:

```bash
python -m c21.test_c21
```

Código del ensayo: [c21/test_c21.py](../c21/test_c21.py). No se ejecutan preguntas de la defensa ni llamadas de pago. Las métricas C19 y pruebas C20 se conservan como antecedentes separados.
