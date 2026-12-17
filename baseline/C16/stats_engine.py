"""Typed quantitative planning, selection and reproducible calculations, zero API."""
import re,datetime,calendar
from dataclasses import dataclass,asdict
from decimal import Decimal as D
from collections import defaultdict
from catalog import Catalogue,norm,AGGREGATES
INSUFFICIENT='No dispongo de evidencia suficiente para responder'
class Refusal(ValueError):pass
MONTHS=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
# Explicit analytical windows, not claims about exact event boundaries.
WINDOWS=[(r'gran depresion|crisis de 1929',1929,1939,'ventana analítica de la Gran Depresión'),(r'pandemia|covid.?19',2019,2023,'ventana analítica: año previo (2019), pandemia y recuperación hasta 2023'),(r'crisis financiera (?:de |del )?2008|gran recesion',2007,2012,'ventana analítica alrededor de la crisis financiera'),(r'crisis del petroleo|estanflacion|anos setenta|decada de los setenta',1970,1979,'década de 1970')]
@dataclass(frozen=True)
class Plan:
 metric:str;geos:tuple;frequency:str;periods:tuple;op:str;context:str;unit_hint:str|None=None;latest:bool=False;base_hint:int|None=None;source_hint:str|None=None
def periods_between(y0,y1,freq):
 if y0>y1 or y0<1900 or y1>2100 or y1-y0>126:raise Refusal('intervalo invertido o fuera de 1900–2100')
 if freq=='A':return tuple(f'{y:04d}-01-01' for y in range(y0,y1+1))
 step=1 if freq=='M' else 3
 return tuple(f'{y:04d}-{m:02d}-01' for y in range(y0,y1+1) for m in range(1,13,step))
def classify(q,cat):
 n=norm(q);metrics=cat.metrics(q)
 # Causal or definitional questions are not numerical simply because they contain an indicator.
 causal=bool(re.search(r'\b(por que|causas|factores|explica|explicame|consecuencias|que significa|que se entiende|define|como se define|como se calcula|diferencia conceptual)\b',n))
 quant=bool(re.search(r'\b(evolucion\w*|cambi\w*|trayectoria|vari\w*|compar\w*|cuant\w*|cual fue|cual era|cual es|que pais|en que medida|valor|cifra|media|promedio|tendencia|diferencia|variacion|calcula|maximo|minimo|monoton\w*|que porcentaje|que nivel|que tasa|aumento|aument\w*|cayo|caida|reducci\w*|recuper\w*|entre|desde|acumulad\w*)\b',n))
 dated=bool(re.search(r'\b(?:19|20)\d{2}\b',n) or any(re.search(p,n) for p,*_ in WINDOWS) or re.search(r'ultimo (?:dato|ano|periodo) disponible',n))
 if causal and quant and metrics and dated and re.search(r'\b(evolucion\w*|cuant\w*|compara\w*|caida|aumento|variacion)\b',n):return 'mixta'
 if causal:return 'documental'
 if (metrics and quant and dated) or (metrics and quant and re.search(r'\b(cual fue|cuanto|valor|tasa|calcula|compar\w*)\b',n)):return 'estadistica'
 # Explicit statistical request unknown indicator: refuse rather than fabricate via RAG.
 if dated and quant and re.search(r'\b(cuanto|cual fue|que porcentaje|que tasa|cifra|valor|pib)\b',n):return 'estadistica'
 return 'documental'
def parse(q,cat):
 n=norm(q)
 if re.search(r'\b(pronostico|prediccion|prevision|proyecta|correlacion|regresion|causalidad)\b',n):raise Refusal('operación no implementada o predicción solicitada')
 if re.search(r'\b(ajustado estacionalmente|desestacionalizado|sin ajuste estacional|ajuste estacional)\b',n):raise Refusal('no se ha validado el ajuste estacional solicitado')
 if re.search(r'\b(drop table|delete from|insert into|alter table|pragma|update observations)\b',n):raise Refusal('instrucción no permitida')
 metrics=cat.metrics(q)
 if len(metrics)!=1:raise Refusal('indicador ausente o múltiple; especifique una magnitud por consulta')
 metric=metrics[0]
 if re.search(r'\b(pib por habitante|pib per capita)\b',n) and metric not in ('real_gdppc','nominal_gdppc','ppp_gdppc','historical_growth_pc'):raise Refusal('especifique PIB por habitante real, nominal o PPA')
 geos=cat.geos(q)
 if metric in ('brent','wti') and not geos:geos=('OIL_'+metric.upper(),)
 if not geos:raise Refusal('territorio no explícito')
 if len(geos)>12:raise Refusal('máximo de 12 territorios por consulta')
 # Geographic ambiguity: "Europa" and EU are distinct, never substituted.
 base_match=re.search(r'\b(?:ano base|base)\s*(19\d{2}|20\d{2})\b|\b(19\d{2}|20\d{2})\s*=\s*100\b',n)
 base_hint=int(next(x for x in base_match.groups() if x)) if base_match else None
 n_dates=n[:base_match.start()]+n[base_match.end():] if base_match else n
 ys=list(dict.fromkeys(int(a) for a in re.findall(r'\b(?:18|19|20)\d{2}\b',n_dates)))
 if any(y<1900 or y>2100 for y in ys):raise Refusal('fecha fuera del alcance 1900–2100')
 latest=bool(re.search(r'\b(ultimo|ultima) (?:dato|cifra|ano|periodo) disponible\b',n))
 if not latest and re.search(r'\b(hoy|actualmente|ahora mismo|en la actualidad|a dia de hoy)\b',n):raise Refusal('la fuente es una instantánea, no información en tiempo real; especifique fecha o solicite último dato disponible')
 freq='A';context='Frecuencia anual por defecto cuando no se especifica otra.'
 monthids=[i+1 for i,m in enumerate(MONTHS) if re.search(r'\b'+m+r'\b',n)]
 quarter=re.search(r'\b(?:([1-4])\s*(?:er|o|º)?\s+trimestre|([1-4])t|t([1-4])|q([1-4])|(?:primer|segundo|tercer|cuarto) trimestre)\b',n)
 if monthids or re.search(r'\bmensual(?:es)?\b',n):freq='M'
 if quarter or re.search(r'\btrimestral(?:es)?\b',n):
  if freq=='M':raise Refusal('frecuencias incompatibles')
  freq='Q'
 if re.search(r'\b(quinquenal|cada cinco anos|cada 5 anos)\b',n):freq='5Y'
 if re.search(r'\b(semestre|semestral|diario|diaria|semanal)\b',n):raise Refusal('frecuencia no implementada')
 if not ys and not latest:
  hits=[(a,b,label) for p,a,b,label in WINDOWS if re.search(p,n)]
  if len(hits)!=1:raise Refusal('periodo no explícito; indique años')
  y0,y1,label=hits[0];ys=[y0,y1];context=label+' (convención declarada, puede solicitar otro intervalo).'
  force_range=True
 else:force_range=False
 if latest and ys:raise Refusal('el último dato y años explícitos no se combinan sin aclaración')
 has_interval=force_range or bool(re.search(r'\b(entre|desde|hasta|durante|evolucion\w*|tendencia|serie|a lo largo|media|promedio|monoton\w*|acumulad\w*|maximo|minimo|pico|caida)\b',n))
 if latest:periods=()
 elif monthids:
  if len(monthids)!=1 or len(ys)!=1:raise Refusal('consulta mensual ambigua; indique un mes y año o intervalo anual mensual')
  periods=(f'{ys[0]}-{monthids[0]:02d}-01',)
 elif quarter:
  if len(ys)!=1:raise Refusal('trimestre concreto requiere un único año')
  qnum=next((int(a) for a in quarter.groups() if a),None) or next((i+1 for i,s in enumerate(('primer','segundo','tercer','cuarto')) if s in quarter.group()),None)
  if not qnum:raise Refusal('trimestre ambiguo')
  periods=(f'{ys[0]}-{1+3*(qnum-1):02d}-01',)
 elif freq=='5Y':
  if len(ys)==2 and has_interval and (ys[1]-ys[0])%5==0:periods=tuple(f'{y}-01-01' for y in range(ys[0],ys[1]+1,5))
  elif len(ys)==1:periods=(f'{ys[0]}-01-01',)
  else:raise Refusal('periodos quinquenales no compatibles')
 elif len(ys)==2 and has_interval:periods=periods_between(ys[0],ys[1],freq)
 elif freq in ('M','Q'):
  if len(ys)!=1:raise Refusal('intervalo subanual ambiguo')
  periods=periods_between(ys[0],ys[0],freq)
 else:periods=tuple(f'{y:04d}-01-01' for y in ys)
 if len(periods)*len(geos)>1800:raise Refusal('consulta demasiado extensa, reduzca intervalo o territorios')
 op='series' if len(periods)>1 or len(geos)>1 else 'value'
 if re.search(r'\b(acumulad\w*)\b',n):op='cumulative'
 elif re.search(r'\b(media|promedio)\b',n):op='mean'
 elif re.search(r'\b(maximo|maxima|pico|valor mas alto)\b',n):op='max'
 elif re.search(r'\b(minimo|minima|valor mas bajo)\b',n):op='min'
 elif re.search(r'\b(monoton\w*|tendencia|evolucion\w*)\b',n):op='trend'
 elif re.search(r'\b(acumulad\w*)\b',n):op='cumulative'
 elif re.search(r'\b(variacion relativa|cambio porcentual|crecio en porcentaje|cuanto crecio|cuanto cayo|caida porcentual)\b',n):op='relative'
 elif re.search(r'\b(diferencia|puntos porcentuales|brecha|cuanto cambio|variacion absoluta|cuanto aumento)\b',n):op='diff'
 elif re.search(r'\b(que pais|cual (?:pais|territorio)).*\b(mayor|superior|menor)\b',n):op='winner_min' if 'menor' in n else 'winner'
 # Requested exact units constrain source selection. A number from a different unit is never silently returned.
 unit_hint=None
 if re.search(r'\b(euros|eur)\b',n):unit_hint='eur'
 if re.search(r'\b(dolares|usd)\b',n):
  if unit_hint:raise Refusal('dos monedas solicitadas')
  unit_hint='usd'
 if re.search(r'\b(ppa|paridad de poder adquisitivo)\b',n):unit_hint='ppa'
 if re.search(r'\b(indice de volumen|2010=100)\b',n):unit_hint='index'
 if re.search(r'\b(puntos porcentuales|porcentaje del pib|% del pib|por ciento del pib)\b',n) and not unit_hint:unit_hint='percent'
 if 'cuenta corriente' in n and metric in ('trade','balance','exports','imports'):raise Refusal('cuenta corriente no equivale al saldo comercial')
 if 'gobierno central' in n and metric=='debt':raise Refusal('gobierno central no equivale al gobierno general')
 if re.search(r'\b(solo bienes|mercancias)\b',n) and metric in ('trade','balance','exports','imports'):raise Refusal('la serie es de bienes y servicios, no solo mercancías')
 if metric in ('trade','debt','exports','imports','balance') and unit_hint in ('usd','eur'):raise Refusal('no se dispone de valores monetarios comparables para la magnitud solicitada')
 source_hint=None
 for pattern,hint in [(r'\bfred\b','fred'),(r'\beurostat\b','eurostat'),(r'\b(banco mundial|world bank)\b','worldbank'),(r'\b(naciones unidas|onu)\b','un')]:
  if re.search(pattern,n):
   if source_hint:raise Refusal('varias fuentes explícitas; consulte por separado')
   source_hint=hint
 return Plan(metric,geos,freq,periods,op,context,unit_hint,latest,base_hint,source_hint)
def unit_ok(s,h):
 if not h:return True
 n=norm(s.unit)
 return {'eur':('eur' in n or 'euro' in n) and 'index' not in n and 'indice' not in n,'usd':('usd' in n or 'dolar' in n) and 'ppa' not in n,'ppa':('ppa' in n or 'paridad' in n),'index':('indice' in n),'percent':('%' in n or 'percent' in n or 'porcentaje' in n)}[h]
def quality(s):
 # Prefer exact archived/publication snapshots; transcriptions remain candidates only with explicit disclosure.
 st=' '.join(s.statuses)
 return 0 if ('transcri' in st or 'manual_table' in st) else 2 if ('published' in st or 'publisher_' in st or 'byte_exact' in st or 'snapshot' in st) else 1
def select(plan,cat):
 groups=defaultdict(dict)
 for g in plan.geos:
  for s in cat.bygeo.get(g,[]):
   if s.family!=plan.metric or s.frequency!=plan.frequency or not unit_ok(s,plan.unit_hint):continue
   if plan.base_hint is not None and str(s.base_year)!=str(plan.base_hint):continue
   source_text=norm(' '.join([s.dataset,*s.source_urls]))
   if plan.source_hint and not ({'un':('un.org','un_ama'),'fred':('fred','stlouisfed'),'eurostat':('eurostat','ec.europa.eu'),'worldbank':('worldbank','world_bank')}[plan.source_hint] and any(t in source_text for t in {'un':('un.org','un_ama'),'fred':('fred','stlouisfed'),'eurostat':('eurostat','ec.europa.eu'),'worldbank':('worldbank','world_bank')}[plan.source_hint])):continue
   groups[s.group].setdefault(g,[]).append(s)
 candidates=[]
 for group,per in groups.items():
  if set(per)!=set(plan.geos):continue
  # Ambiguous duplicates are not silently stitched. Enumerate only a unique series per definition/geo.
  if any(len(x)!=1 for x in per.values()):continue
  selected=[per[g][0] for g in plan.geos]
  if plan.latest:
   common=min(s.end for s in selected);periods=(common,)
  else:periods=plan.periods
  observed=[cat.rows(s,periods) for s in selected]
  if not periods or any([r['period'] for r in rr]!=sorted(periods) for rr in observed):continue
  observed=[[{r['period']:r for r in rr}[p] for p in periods] for rr in observed]
  candidates.append((selected,observed,periods))
 if not candidates:raise Refusal('no hay serie única y completa con las mismas definiciones, frecuencia, unidad/base y fuente para todos los territorios y periodos solicitados')
 # Priorities: exact original > transcription, then known comparable source for specific family; no splice.
 def score(c):
  ss,_,_=c
  return (min(quality(s) for s in ss),sum(quality(s) for s in ss),ss[0].dataset=='UN_AMA_2024_TABLE4' and all(g in AGGREGATES for g in plan.geos))
 candidates.sort(key=score,reverse=True)
 chosen=candidates[0];alts=[]
 # Never silently collapse disagreement. Identify competing full-coverage candidates.
 for ss,rs,ps in candidates[1:]:
  a,b=chosen[0][0],ss[0]
  comparable=(chosen[2]==ps and a.indicator==b.indicator and a.unit==b.unit and a.base_year==b.base_year and a.frequency==b.frequency)
  conflict=comparable and any(D(str(x['value']))!=D(str(y['value'])) for u,v in zip(chosen[1],rs) for x,y in zip(u,v))
  alts.append({'dataset':b.dataset,'series_ids':[s.series_id for s in ss],'unit':b.unit,'base_year':b.base_year,'same_definition_label_and_unit':comparable,'different_observed_values':bool(conflict),'periods':list(ps),'values':[[r['value'] for r in rr] for rr in rs],'source_urls':[list(s.source_urls) for s in ss]})
  if score((ss,rs,ps))==score(chosen) and (not comparable or conflict):raise Refusal('varias series con igual prioridad y distinta definición o cifras; especifique fuente o unidad')
 return (*chosen,alts)
def fmt(v):
 a=D(str(v))
 # Keep reproducible underlying values; display rounded to 3 decimals, no invented precision.
 s=format(a.quantize(D('0.001')),'f').rstrip('0').rstrip('.')
 return ('0' if s in ('-0','') else s).replace('.',',')
def change_unit(u):
 n=norm(u)
 if 'percent' in n or '%' in n or 'porcentaje' in n:return 'puntos porcentuales'
 if 'indice' in n:return 'puntos del índice'
 return u
def calculate(plan,series,rows,periods):
 # Group deterministic operations over complete observed series.
 values=[[D(str(r['value'])) for r in rr] for rr in rows]
 u=series[0].unit;du=change_unit(u);out=[]
 if plan.op=='value':return [{'geo':s.geo_id,'value':str(v[0]),'unit':u} for s,v in zip(series,values)]
 if plan.op in ('winner','winner_min'):
  if len(periods)!=1 or len(series)<2:raise Refusal('comparación de ganador requiere una fecha y varios territorios')
  best=(max if plan.op=='winner' else min)(v[0] for v in values);return [{'best_geos':[s.geo_id for s,v in zip(series,values) if v[0]==best],'value':str(best),'unit':u}]
 if plan.op=='diff' and len(series)>1:
  if len(series)!=2:raise Refusal('una diferencia direccional requiere dos territorios')
  return [{'period':p,'order':f'{series[1].geo_id} menos {series[0].geo_id}','difference':str(b-a),'unit':du} for p,a,b in zip(periods,*values)]
 for s,v in zip(series,values):
  z={'geo':s.geo_id,'unit':u}
  if plan.op in ('series','trend'):
   if len(v)>1:
    z.update({'start':str(v[0]),'end':str(v[-1]),'net_change':str(v[-1]-v[0]),'net_change_unit':du,'monotonic':all(a<=b for a,b in zip(v,v[1:])) or all(a>=b for a,b in zip(v,v[1:])), 'min':str(min(v)),'min_periods':[p for p,x in zip(periods,v) if x==min(v)],'max':str(max(v)),'max_periods':[p for p,x in zip(periods,v) if x==max(v)]})
    if du!='puntos porcentuales' and v[0]>0:z['relative_change_pct']=str((v[-1]/v[0]-1)*100)
   else:z['value']=str(v[0])
  elif plan.op=='mean':z.update(value=str(sum(v)/len(v)),note='media aritmética no ponderada de observaciones')
  elif plan.op in ('max','min'):
   a=(max if plan.op=='max' else min)(v);z.update(value=str(a),periods=[p for p,b in zip(periods,v) if a==b])
  elif plan.op in ('diff','relative','cumulative'):
   if len(v)<2:raise Refusal('operación requiere al menos dos observaciones')
   if plan.op=='diff':z.update(value=str(v[-1]-v[0]),unit=du,note='última menos primera')
   elif plan.op=='relative':
    if v[0]<=0:raise Refusal('base inicial no positiva')
    z.update(value=str((v[-1]/v[0]-1)*100),unit='% de cambio relativo',note='última / primera − 1')
   elif plan.metric in ('growth','inflation','historical_growth_pc'):
    if plan.frequency!='A' or any(int(b[:4])-int(a[:4])!=1 for a,b in zip(periods,periods[1:])) or any(a<=-100 for a in v):raise Refusal('capitalización exige tasas anuales consecutivas válidas')
    p=D(1)
    for a in v:p*=1+a/100
    z.update(value=str((p-1)*100),unit='% acumulado',note='producto de (1+tasa/100) de todos los años, respecto al año anterior al primero')
   else:
    if du=='puntos porcentuales' or v[0]<=0:raise Refusal('no acumular tasas de nivel o base no positiva')
    z.update(value=str((v[-1]/v[0]-1)*100),unit='% acumulado',note='última / primera − 1')
  else:raise Refusal('operación no implementada')
  out.append(z)
 return out
def render(plan,ss,rows,periods,stats,alts,cat):
 name=lambda g:cat.geo_names.get(g,g)
 lines=[f'**{ss[0].indicator}** · {ss[0].unit} · frecuencia {ss[0].frequency} · fuente: {ss[0].dataset}.', 'Periodo(s): '+(', '.join(periods) if len(periods)<=3 else periods[0]+' a '+periods[-1])+'.',plan.context]
 if ss[0].base_year:lines.append('Año base: '+str(ss[0].base_year)+'.')
 if plan.op in ('series','trend') or len(periods)>1 or len(ss)>1:
  lines+=['','| Periodo | '+' | '.join(name(s.geo_id)+f' [S{i+1:02}]' for i,s in enumerate(ss))+' |','|---|'+'---:|'*len(ss)]
  per=[{r['period']:r['value'] for r in rr} for rr in rows]
  for p in periods:lines.append('| '+(p[:4] if ss[0].frequency=='A' else p)+' | '+' | '.join(fmt(v[p]) for v in per)+' |')
 lines+=['','**Cálculo reproducible:**']
 for z in stats:
  if 'best_geos' in z:lines.append('- '+', '.join(name(g) for g in z['best_geos'])+': '+fmt(z['value'])+' '+z['unit']);continue
  if 'difference' in z:lines.append(f"- {z['period']}: {z['order']} = {fmt(z['difference'])} {z['unit']}");continue
  prefix='- '+name(z['geo'])+': '
  if 'value' in z:lines.append(prefix+fmt(z['value'])+' '+z['unit']+(' ('+z['note']+')' if 'note' in z else '')+(' en '+', '.join(z['periods']) if 'periods' in z else ''))
  elif 'net_change' in z:lines.append(prefix+'de '+fmt(z['start'])+' a '+fmt(z['end'])+'; cambio neto '+fmt(z['net_change'])+' '+z['net_change_unit']+'; '+('trayectoria monótona' if z['monotonic'] else 'trayectoria no monótona')+'; mínimo '+fmt(z['min'])+' ('+', '.join(p[:4] for p in z['min_periods'])+'), máximo '+fmt(z['max'])+' ('+', '.join(p[:4] for p in z['max_periods'])+').'+(' Variación relativa: '+fmt(z['relative_change_pct'])+' %.' if 'relative_change_pct' in z else ''))
 for i,(s,rr) in enumerate(zip(ss,rows)):
  statuses=sorted({r['status'] for r in rr});urls=sorted({r['source_url'] for r in rr if r['source_url']})
  lines.append(f'[S{i+1:02}] {s.series_id} | {s.geo_id} | '+', '.join(statuses)+' | '+'; '.join(urls))
  if s.geo_id in AGGREGATES:lines.append('Agregado publicado; no recalculado. '+('; '.join(sorted({r['method'] for r in rr if r.get('method')})) or 'Metodología no disponible.')+' No se dispone de una lista de miembros validada en este motor.')
  if any('transcri' in x or 'manual_table' in x for x in statuses):lines.append('Advertencia: instantánea transcrita; reproducible en SQLite pero no contrastada aquí contra el original íntegro.')
 if alts:lines.append('Existen series alternativas de cobertura completa; se seleccionó una definición común según prioridad de procedencia. Consulte la traza de alternativas; no se han mezclado fuentes.')
 lines.append('Valores mostrados redondeados a 3 decimales como máximo; datos originales en traza. No es una consulta en vivo.')
 return '\n'.join(lines)
def answer(q,cat):
 try:
  p=parse(q,cat)
  if p.metric=='balance':
   # Query each component independently and verify same scope, source, unit/base, frequency.
   from dataclasses import replace
   pe=replace(p,metric='exports');pi=replace(p,metric='imports')
   se,re,periods,ae=select(pe,cat);si,ri,pi_periods,ai=select(pi,cat)
   if periods!=pi_periods or any((a.dataset,a.unit,a.frequency,a.base_year,a.geo_id)!=(b.dataset,b.unit,b.frequency,b.base_year,b.geo_id) for a,b in zip(se,si)):raise Refusal('exportaciones e importaciones no compatibles')
   from dataclasses import replace
   vals=[];derived=[]
   for a,b in zip(re,ri):
    vals.append([{**x,'value':str(D(str(x['value']))-D(str(y['value'])))} for x,y in zip(a,b)])
   for a,b in zip(se,si):derived.append(replace(a,series_id=a.series_id+' − '+b.series_id,indicator='Saldo de bienes y servicios (exportaciones − importaciones)',source_urls=tuple(sorted(set(a.source_urls+b.source_urls)))))
   s=derived;rows=vals;alts=ae+ai;inputs={'exports':re,'imports':ri}
  else:s,rows,periods,alts=select(p,cat);inputs=None
  result=calculate(p,s,rows,periods)
  return {'status':'verified_snapshot','route':'estadistica','answer':render(p,s,rows,periods,result,alts,cat),'plan':asdict(p),'series':[asdict(a) for a in s],'rows':rows,'inputs':inputs,'results':result,'alternatives':alts,'validation':'cálculo determinista sobre instantánea; validez del original según estado de procedencia'}
 except (Refusal,ValueError,TypeError) as e:
  return {'status':'unresolved','route':'estadistica','answer':INSUFFICIENT+'. '+str(e),'reason':str(e)}
