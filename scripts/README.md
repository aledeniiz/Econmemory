# Scripts y estructura de ejecución

| Carpeta | Función |
|---|---|
| [ingesta/](ingesta/) | Adquisición previa, normalización, importación de fuentes e inventario |
| [runtime/](runtime/) | Backend y herramientas C20 congeladas o de respaldo |
| [restaurar_snapshot.py](restaurar_snapshot.py) | Reconstrucción local de las rutas originales y verificación SHA-256 |
| [generar_catalogos.py](generar_catalogos.py) | Catálogos públicos a partir de los datos privados |
| [resumir_evaluacion.py](resumir_evaluacion.py) | Métricas agregadas de la evaluación histórica |

Los módulos congelados se conservan **sin alterar sus bytes**. Para no modificar rutas internas ni la huella C20, el restaurador reconstruye automáticamente el árbol de ejecución original en `.econmemory-local/` (excluido de Git). No se ejecutan los archivos de `ingesta/` o `runtime/` directamente desde el árbol público: se ejecutan desde la instalación restaurada. La ingesta se realiza únicamente al preparar una nueva versión de los datos, nunca durante la defensa.

La aplicación actual está en [c21/](../c21/) y se inicia con [INICIAR_C21.cmd](../INICIAR_C21.cmd). El lanzador copia el paquete C21 a la instalación privada. [local_web/](../local_web/) corresponde a la interfaz de respaldo C20. La interfaz de referencia congelada en `runtime/web/` se conserva para reproducir la prueba HTTP original, no como una aplicación adicional de entrega.
