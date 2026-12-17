# Pruebas de C21 y de la base C20

La versión actual C21 tiene su prueba específica en [c21/test_c21.py](../c21/test_c21.py). Tras ejecutar el lanzador C21 y cerrar la aplicación, desde `.econmemory-local/` con el entorno activo:

```bash
python -m c21.test_c21
```

[Pruebas documentadas de C21](../evaluation/pruebas_c21.md).

## Regresiones de la base C20

Tras [restaurar el snapshot privado](../README.md#ejecución-local), activar el entorno Python y ejecutar desde **.econmemory-local/**:

```bash
python -m pytest -q tests
python test_web_smoke.py
python test_uax_live.py
```

Las dos primeras reproducen las pruebas del motor C20 y la integración HTTP. La tercera comprueba seis consultas de la ruta local sin llamar al modelo. Ninguna de ellas mide por sí sola el rendimiento generativo de C20.

[Resultados documentados de C20-UAX](../evaluation/pruebas_c20.md).
