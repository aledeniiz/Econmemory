# Bitácora de desarrollo

Resumen de los ciclos registrados, separando las pruebas generativas reales de la verificación local.

| Ciclo | Intervención principal | Evidencia |
|---|---|---|
| C16 | Simulacro provisional, referencia de utilidad | 4,05/10 comunicado |
| C17 | Ampliación de fuentes y motor de interpretación/cálculos | 6,07/10 en 61 preguntas ejecutadas |
| C18 | Ajustes de recuperación, abstenciones y economía de contexto | 7,92/10 en 12 inéditas; 7,22/10 en 18 casos comparables |
| C19 | Contrastes históricos y recuperación de evidencia | 9,25/10 en 20 inéditas; 8,82/10 en 38; 8,33 en mismas 18 |
| C20 | Correcciones puntuales de ranking, disponibilidad y carencias redundantes | 58 pruebas locales, integración HTTP |
| C20-UAX | Contrato literal de abstención, recuperación de parte respaldada y verificación académica | 63 pruebas locales; 0 llamadas API nuevas |
| **C21 (versión actual de entrega)** | Cobertura parcial, síntesis comparativa, planificación y recuperación reforzada; base C20 intacta | Pruebas locales específicas superadas y ensayos manuales; sin nueva puntuación generativa global |
| Presentación del repositorio | Catálogos derivados, métricas por categoría, documentación y organización | Sin modificar el motor congelado |

Las preguntas y rúbricas de evaluación se mantienen separadas del sistema y la publicación pública no contiene los textos completos. Las muestras inéditas de distintos ciclos no son una comparación emparejada; sí lo son las 18 preguntas C18/C19. La última puntuación de una cohorte generativa formal corresponde a C19, no a C20-UAX ni C21. [Flujo animado histórico de C20](assets/arquitectura.gif).

## Aprendizajes

- La existencia de datos no implica que la pregunta esté bien interpretada: verificar indicadores, unidades, método y periodo antes de calcular.
- La recuperación debe conservar el contexto de cada episodio, no sólo palabras coincidentes.
- La validación no debe eliminar una parte comprobada cuando falte otra.
- Mantener un snapshot y su manifiesto reduce diferencias entre Colab, web y evaluación.
- Un resultado interno favorable no garantiza generalización universal; preservar pruebas, incertidumbre y limitaciones.

## Criterio de cierre

No abrir más ciclos de reingeniería sin un caso de fallo nuevo. Priorizar la demostración de C21, demostración e informe de cinco preguntas desconocidas.
