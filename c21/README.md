# EconMemory C21 · aplicación actual de entrega

C21 es la aplicación actual de entrega, construida sobre el snapshot C20-UAX congelado. El único modelo lingüístico es `gpt-6-luna`.
No modifica SQLite, los documentos originales, los validadores C20, el
modelo ni la sesión de C20. Usa el puerto local 8766 y un historial independiente.

## Inicio
Con el snapshot privado ya restaurado, abre `INICIAR_C21.cmd` en la raíz.
Si ya tienes EconMemory instalado con el iniciador individual de Windows,
usa la actualización autónoma C21 entregada aparte. No necesita otra
instalación de Python ni publicar la clave. Para volver a C20, cierra C21
y utiliza `INICIAR_C20_RESPALDO.cmd` o el iniciador individual anterior.

## Mejoras generales
- Planificación: instrucciones para preguntas históricas amplias, recuperación
  cualitativa de rechazos por alcance, una reparación acotada del AST y
  preservación simultánea de excursiones temporales y extremos explícitos.
- Cobertura parcial: las hojas de consulta bien formadas recuperan las
  observaciones disponibles de una única definición; identifican los periodos
  ausentes. Los operadores matemáticos conservan el requisito de cobertura
  completa de C20.
- Síntesis determinista: extremos observados, evolución entre observaciones,
  medias aritméticas y diferencias sobre periodos comunes de series compatibles.
  Gráfico conjunto sin unir periodos faltantes. No infiere causalidad.
- Recuperación documental: conserva el paquete original, añade candidatos
  compatibles de otras fuentes y permite una reformulación acotada de una
  tarea documental sin afirmaciones verificadas. Se conserva la auditoría
  de citas y afirmaciones del único LLM.

## Verificación y límites
`python -m c21.test_c21` desde el runtime instalado ejecuta pruebas pequeñas
sobre el snapshot real: regresión de consultas completas, cobertura parcial,
bloqueo de operadores con datos incompletos, AST de pregunta compuesta,
recuperación documental, HTTP, español, Excel y huellas SHA-256 de C20.
Sin llamadas API. La calidad generativa histórica, incluida la crisis griega,
requiere una evaluación generativa más amplia; el autor ha realizado ensayos manuales con API. C21 no añade nuevas fuentes en esta revisión. Las etiquetas internas «experimental» describen este alcance de evaluación, no la versión seleccionada para la entrega.
Las respuestas históricas sin evidencia siguen absteniéndose. No es una
evaluación de precisión global ni una garantía de mejora para todas las preguntas.
