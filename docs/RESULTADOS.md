# Resultados experimentales · versiones C16–C21
| Versión | Evaluación real | Utilidad /10 |
|---|---:|---:|
| C16 | simulacro provisional | 4,05 |
| C17 | 61 preguntas ejecutadas | 6,07 |
| C18 | 12 nuevas | 7,92 |
| C19 | 20 nuevas | 9,25 |
| C19 | 38 (18 regresión + 20 nuevas) | 8,82 |
| C20-UAX | 63 pruebas automáticas locales | no medida |
| **C21 (versión actual)** | Pruebas locales específicas y ensayos manuales | no medida |

Los bancos inéditos son distintos: no atribuir toda diferencia a arquitectura. Comparación emparejada de las 18 preguntas de C18/C19: 7,22→8,33 de utilidad. C19: 134/134 citas textuales verificadas, 0 errores de ejecución, coste registrado aproximado 0,2511428 USD (0,006609 por pregunta); 117 originales comprobados mediante huellas. La evaluación interna no equivale a la del profesor; una rúbrica más estricta de coherencia en las 20 inéditas da 8,00/10. Las tarifas representan estimaciones registradas.
 
C20: corrección de ranking de hojas compatibles, recuperación determinista restringida cuando una consulta anual de diferencias IPC o ratio comercio/PIB dispone de entradas compatibles, supresión exclusivamente de limitaciones cuantitativas redundantes y alcance explícito de incertidumbres documentales. Motor de cálculo y corpus originales no modificados. 63 pruebas (51 heredadas, 7 C20 y 5 de aceptación UAX) y prueba HTTP de integración local; cero llamadas API nuevas. El contrato UAX asegura la frase literal cuando sólo una parte es válida y evita publicar afirmaciones rechazadas incluso sin unknown. No se ha comprobado rendimiento generativo C20 ni visualización mediante navegador real (binario ausente); JS validado sintácticamente. Los resultados históricos de C19 se conservan en el CSV privado EconMemory_C19_Calificacion_Real_38.csv, dentro de la entrega académica. Los resultados por ID y estadísticas reproducibles se publican en [evaluation/](../evaluation/README.md); no son una evaluación generativa de C20.


**C21:** conserva el motor y los 403 archivos congelados de C20. Se verificaron regresiones, cobertura parcial, bloqueo de operaciones sobre intervalos incompletos, comparaciones deterministas, recuperación de candidatos documentales, HTTP, Excel y presentación en español. Véase [evidencia C21](../evaluation/pruebas_c21.md). No se repitió una cohorte generativa formal.

La calificación desglosada con las 38 preguntas y respuestas se conserva en el paquete privado de entrega, no en GitHub público. Las métricas agregadas y los inventarios sí se versionan.
