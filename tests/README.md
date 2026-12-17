# Pruebas

Tras [restaurar el snapshot privado](../README.md#ejecución-local), activar el entorno Python y ejecutar desde **.econmemory-local/**:

```bash
python -m pytest -q tests
python test_web_smoke.py
python test_uax_live.py
```

Las dos primeras reproducen las pruebas del motor C20 y la integración HTTP. La tercera comprueba seis consultas de la ruta local sin llamar al modelo. Ninguna de ellas mide por sí sola el rendimiento generativo de C20.

[Resultados documentados](../evaluation/pruebas_c20.md).
