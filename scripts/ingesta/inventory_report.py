from pathlib import Path
import json,sqlite3,csv,collections,os
R=Path(__file__).resolve().parent
build=json.loads((R/'results/build.json').read_text());sources=json.loads((R/'data/sources.json').read_text());chunks=[json.loads(l) for l in (R/'data/chunks.jsonl').open()];groups=collections.defaultdict(list)
for x in chunks:groups[x['source']].append(x)
with (R/'results/sources_inventory.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['name','type','status','url','downloaded_at','bytes','sha256','local_original','failed_attempts'])
 for x in sources:w.writerow([x['name'],x['kind'],x['status'],x['url'],x.get('downloaded_at'),x.get('bytes'),x.get('sha256'),x.get('path'),json.dumps(x.get('attempts',[]))])
with (R/'results/document_coverage.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['source','title','url','chunks','event_start','event_end','explicit_years_present','published_at','original_bundled','original_path'])
 for name,xs in groups.items():
  x=xs[0];w.writerow([name,x['title'],x['url'],len(xs),x.get('event_start'),x.get('event_end'),'|'.join(map(str,sorted({y for r in xs for y in r.get('event_years',[])}))),x.get('published_at'),(R/x['original_path']).exists() if x.get('original_path') else False,x.get('original_path')])
db=sqlite3.connect(R/'data/economics.sqlite');registry=json.loads((R/'data/countries.json').read_text());geos={r[0] for r in db.execute('select distinct geo from series')};inv=dict(**build,wb_countries_territories=sum(g in geos and not x['aggregate'] for g,x in registry.items()),original_document_sources_bundled=sum((R/xs[0]['original_path']).exists() if xs[0].get('original_path') else False for xs in groups.values()),datasets=dict(db.execute('select dataset,count(*) from series group by dataset').fetchall()),downloaded=sum(x['status']=='downloaded' for x in sources),failed=[x['name'] for x in sources if x['status']!='downloaded'])
(R/'results/inventory.json').write_text(json.dumps(inv,ensure_ascii=False,indent=2));print(json.dumps(inv,ensure_ascii=False,indent=2))
summary=json.loads((R/'results/summary.json').read_text());ab=json.loads((R/'results/retrieval_ablations.json').read_text());tests=(R/'results/tests.log').read_text();testline=next((x for x in tests.splitlines() if ' passed' in x),'See test log')
report=f'''# EconMemory C17 — entrega reconstruida y resultados ejecutados

La base ampliada y el motor están implementados. **No se ha demostrado una utilidad >8/10.** El flujo generativo C17 no se ha ejecutado: este entorno no tiene OPENAI_API_KEY configurada. Se entrega un notebook que permite ejecutarlo en Google Colab, con clave oculta y presupuesto mediante formulario, sin editar código.

## Resultado de implementación

- {inv['observations']:,} registros estadísticos, {inv['series']:,} series y {inv['wb_countries_territories']} identificadores de países/territorios del registro Banco Mundial con datos. Los {inv['geo_ids']} IDs geográficos totales incluyen regiones, agregados, entidades históricas, petróleo y paneles locales; no son {inv['geo_ids']} países.
- {inv['chunks']:,} fragmentos de {inv['document_sources']} documentos. Se añadieron {inv['new_chunks']} fragmentos de {inv['new_document_sources']} documentos, todos con original. Hay {inv['original_document_sources_bundled']} documentos con original presente; 123 heredados conservan texto/URL/hash declarado sin original íntegro disponible.
- 24 indicadores WDI, 14 series FRED, Eurostat, FMI, OCDE, ONU WPP2024, Maddison 2020, Fed History, BCE, Bundesbank, Banco de Japón y Banco Mundial, además de las instantáneas de C16. Datos y formatos PDF, TXT, CSV, Excel y SQLite integrados. Los TXT son intermedios persistidos de los textos oficiales que realmente se trocean.
- Intérprete semántico con gpt-6-luna, confirmado en el registro real anterior de C16. Plan de tareas y AST, con países, indicadores, periodos, frecuencia, unidades, base, restricciones y operaciones cerradas. SQLite parametrizado y Decimal; nunca SQL ni cifras calculadas por el LLM.
- Valores, series, comparación, diferencias absolutas/relativas, crecimiento compuesto, capitalización, medias, extremos, rankings, ratios y operaciones compuestas. Sin conversiones monetarias, interpolación o agregaciones de frecuencia implícitas. No mezcla deuda central/general ni nominal/real.
- Descomposición y resolución por partes. Una carencia no elimina los resultados válidos de otras partes.
- Recuperación local léxica, expansión bilingüe, reformulaciones del único LLM, selección por faceta, restricciones del acontecimiento, reranking por episodio y deduplicación. LSA está implementado para ensayos y desactivado tras empeorar resultados. No se ha ejecutado E5 ni cross-encoder nuevo.
- Validador por afirmación: referencias existentes, citas literales, compatibilidad temporal y depuración semántica con el mismo LLM. Esta última sigue pendiente de ejecución real y no es una prueba independiente.

El parser local lingüístico no publica cifras automáticamente. Durante el primer trabajo se observó que podía calcular correctamente un plan que no representaba lo pedido. Se ha eliminado esa vía de publicación: sin LLM o plan explícito, la aplicación recupera candidatos y explica qué falta. Esto evita presentar las limitaciones del parser como respuestas verificadas.

## Fuentes y cobertura real

Se conservaron {inv['downloaded']} descargas y tres intentos fallidos: {', '.join(inv['failed'])}. Maddison 2023 devolvió HTML de protección; se utilizó el Excel oficial Maddison 2020 de Groningen. Los dos indicadores WDI fallidos tienen alternativas parciales en fuentes incorporadas, pero no se declaran como descargados. Hay revisiones y definiciones solapadas: el número de registros no representa hechos económicos independientes.

`data/sources.json` y `results/sources_inventory.csv` contienen URL, fecha, tamaño, hash y fallos. `data/raw/` conserva originales. `data/coverage.csv` identifica unidades, base, frecuencia y todos los periodos exactos presentes por serie. `results/document_coverage.csv` distingue metadatos de acontecimiento y publicación, sin inventar fechas desconocidas.

No hay cobertura universal de cualquier indicador/país desde 1900. Antes de 1960 predomina Maddison para población/PIB por habitante y series históricas específicas. Los agregados publicados no se convierten en conjuntos de países armonizados inventados. La composición/metodología debe explicarse o declararse no disponible cuando limite una comparación. El FMI conserva incertidumbre de observado/estimación/proyección por país y exige aceptación explícita. ONU excluye proyecciones desde 2024.

## Pruebas y recuperación

**{testline}**. Se probaron matemáticas, unidades, frecuencias, datos ausentes, capitalización, CAGR, división por cero, fuente común, rechazo de SQL libre, citas, abstención parcial, formatos UAX, consulta sin red y catálogo regional. Los callbacks simulados son pruebas de contrato; no se presentan como llamadas reales a Luna.

El entorno temporal se perdió antes de guardar la primera entrega. Se reconstruyeron código y fuentes y se guardaron checkpoints persistentes. Los resultados incluidos se han vuelto a ejecutar; las trazas perdidas no se utilizan para calcular una nota. El banco final se creó después del nuevo congelado y es distinto del ensayo anterior.

## Ablación de recuperación, 16 casos de desarrollo

| Configuración | Fuente relevante entre los 5 primeros | MRR |
|---|---:|---:|
'''
for x in ab['retrieval']:
 label=('LSA' if x['semantic_lsa'] else 'Léxica/bilingüe')+(' + temporal' if x['temporal'] else '')+(' + reranking' if x['event_rerank'] else '')
 report+=f"| {label} | {100*x['hit5']:.2f} % | {x['mrr']:.4f} |\n"
report+='''
Son etiquetas de fuente aproximadas, no exhaustivas, sobre un conjunto pequeño. No son exactitud factual ni utilidad final. La selección por necesidades se conserva por la mejora de cobertura de ambos episodios en el ensayo; las listas completas y presupuestos están registrados. No se usa este conjunto como prueba de generalización.

## Simulacro final: qué se ejecutó y qué falta

Se generaron 100 preguntas después del congelado: 25 históricas, 25 cuantitativas, 15 comparaciones históricas, 15 cuantitativas, 10 mixtas y 10 insuficientes/ambiguas. Cero coincidencias textuales con las 100 anteriores comprobadas; hay reutilización de temas generales, no certificación de ausencia de solapamiento semántico con todos los ciclos. La autoría es la misma: no es una evaluación ciega externa.

Las 100 consultas se ejecutaron localmente en C17 y en C16. Sin LLM no se evalúa el flujo semántico/generativo completo. En C17 esos resultados son candidatos pendientes, no respuestas correctas, abstenciones correctas ni una nota de utilidad. El CSV conserva vacías las métricas no revisadas: completitud, errores factuales/matemáticos, afirmaciones sin respaldo, abstenciones correctas/evitables y fidelidad. El notebook permite ejecutar realmente plan, redacción y auditoría con el único modelo, registrar llamadas/tokens/latencia/coste y exportar resultados para corrección independiente.

'''
for arm,x in summary.items():report+=f"- {arm}: {x['questions_executed']} consultas, {x['execution_errors']} errores de ejecución, mediana {x['median_seconds']:.4f} s, {x['generative_calls_completed']} llamadas generativas completadas, coste estimado {x['cost_estimate_usd']} USD.\n"
report+='''
Estas latencias excluyen instalación y LLM. No son comparables con el 4,05/10 del banco anterior con Luna real. No se calcula incremento de nota.

La clave numérica externa se ha construido desde originales WDI/FRED/Eurostat/Maddison y una serie anual heredada para Brent, marcada como tal. Los criterios históricos y de completitud requieren revisión humana de los originales. Las claves PRIVATE se entregan separadas del runtime y nunca se cargan en prompts. El script de puntuación no publica nota global hasta completar las 100 revisiones.

## Ejecutar

1. Abre el notebook interactivo o de evaluación en Google Colab.
2. Ejecuta preparación y selecciona `EconMemory_C17_Runtime.zip` en el selector de archivos. También se admite el ZIP completo. No necesitas modificar código.
3. Activa Luna para responder preguntas con el flujo completo. Introduce la clave en entrada oculta y el presupuesto en los campos.
4. Exporta sesión, respuestas y cinco respuestas a Excel auxiliar. El evaluador también exporta el CSV de revisión independiente.

El precio se estima con tarifas heredadas de C16, no con facturas ni consulta de saldo. No se garantiza el gasto real de la cuenta desde el registro local. Las llamadas inciertas bloquean reintentos automáticos; no borres checkpoints para repetirlas.

## Límites pendientes

- El objetivo >80 % permanece sin demostrar. Falta ejecución generativa real y revisión independiente; los tests no sustituyen esa fase.
- El validador semántico comparte el LLM y puede compartir sus errores. La cita literal no prueba por sí sola causalidad o implicación.
- Cobertura histórica/geográfica desigual; originales faltantes en parte del corpus heredado; metadatos de fechas heredados menos fiables que episodios curados.
- Se ha leído el caso oficial `La_memoria_economica_ML.pdf` (UAX, 4 páginas). Se usa literalmente «No dispongo de evidencia suficiente para responder» y se preservan partes útiles. La demostración generativa en directo, la publicación en GitHub y el uso de la plantilla oficial Excel no se han realizado. El Excel auxiliar no sustituye la plantilla del profesor.
- C16 está conservado en baseline como referencia fija, correspondiente al runtime del simulacro de partida. No se incorporaron parches posteriores de otras conversaciones a la referencia de esta comparación.

No se declara un resultado generativo o nota que no se haya obtenido experimentalmente.
'''
(R/'INFORME.md').write_text(report)
(R/'results/execution_environment.json').write_text(json.dumps(dict(openai_api_key_configured=bool(os.environ.get('OPENAI_API_KEY')),new_paid_calls=0,new_paid_cost_usd=0,live_c17='not executed',reason='No configured credential'),indent=2))
