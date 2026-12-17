# Evidencia de ejecución local C20-UAX

| Prueba | Resultado | Alcance |
|---|---|---|
| pytest `tests/` | 63 superadas | 51 heredadas, 7 C20, 5 contrato UAX |
| Integración HTTP | PASS | backend local real, sin API, persistencia, rutas estáticas, rechazo origen externo y Excel |
| Notebook autónomo | PASS | 20 bloques integrados, manifiesto de runtime, frase literal en plan explícito |
| Restauración desde estructura pública | PASS | 355 archivos restaurados con SHA-256, 5 pruebas de aceptación superadas |

Se ejecutaron sin llamadas de pago. La prueba HTTP no equivale a una inspección visual real del navegador. La prueba de notebook no equivale a validación generativa con Luna. No se dispone de una puntuación generativa C20-UAX nueva.

## Ejecutar
Desde `.econmemory-local/`, después de restaurar el snapshot y activar el entorno Python:
```bash
python -m pytest -q tests
python test_web_smoke.py
```

Requieren los datos congelados restaurados. No se ejecutan preguntas de la defensa ni se insertan respuestas esperadas en prompts.

## Verificación de reorganización

La restauración desde la estructura agrupada verificó los 403 archivos del manifiesto (48 presentes en el repositorio y 355 privados). Se repitieron las seis consultas del test local UAX, la prueba HTTP original y una consulta real a la interfaz UAX con exportación Excel, sin llamadas API. No constituye una nueva evaluación generativa.
