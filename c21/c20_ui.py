import os,sys,json,re,unicodedata,time,webbrowser,threading,uuid,getpass
from pathlib import Path
from http.server import HTTPServer
from local_server import LocalHandler
from econmemory.session import Session
from econmemory.quant import Insufficient
from .localizacion_es import prompt_es, public_es, excel_es
from urllib.parse import urlparse, parse_qs
import tempfile, types
from export import export_five
ROOT=Path.cwd()
def norm(t):
 return ' '.join(re.sub('[^a-z0-9 ]',' ',unicodedata.normalize('NFKD',t.lower()).encode('ascii','ignore').decode()).split())
names={}
for code,variants in json.loads((ROOT/'data/iso_names_es.json').read_text(encoding='utf8')).items():
 for name in variants+[code]:
  names.setdefault(norm(name),set()).add(code)
for name,code in [('ee uu','USA'),('eeuu','USA'),('reino unido','GBR'),('estados unidos','USA'),('corea del sur','KOR')]:names[name]={code}
labels={'nominal_gdp':'PIB nominal en dólares corrientes','real_gdp':'PIB real en dólares constantes de 2015','nominal_gdppc':'PIB por habitante en dólares corrientes','real_gdppc':'PIB real por habitante en dólares de 2015','growth':'Crecimiento anual del PIB real (%)','population':'Población (habitantes)','inflation':'Inflación anual del IPC (%)','unemployment':'Desempleo (% de población activa, estimación OIT)','life':'Esperanza de vida (años)','exports_value':'Exportaciones de bienes y servicios en dólares corrientes','imports_value':'Importaciones de bienes y servicios en dólares corrientes','cpi':'Índice de precios de consumo (2010 = 100)'}
terms={'pib':'nominal_gdp','producto interior bruto':'nominal_gdp','producto interno bruto':'nominal_gdp','gdp':'nominal_gdp','pib nominal':'nominal_gdp','pib real':'real_gdp','pib per capita':'nominal_gdppc','pib por habitante':'nominal_gdppc','pib real per capita':'real_gdppc','crecimiento del pib':'growth','crecimiento del pib real':'growth','poblacion':'population','habitantes':'population','inflacion':'inflation','tasa de inflacion':'inflation','paro':'unemployment','tasa de paro':'unemployment','desempleo':'unemployment','tasa de desempleo':'unemployment','esperanza de vida':'life','exportaciones':'exports_value','importaciones':'imports_value','ipc':'cpi'}
def direct(engine,q):
 start=time.perf_counter()
 t=norm(q)
 t=re.sub(r'^(?:dime |dame |muestrame |quiero saber |sabes )?(?:(?:cual|cuanto|que) (?:es|era|fue|ha sido|tiene) |a cuanto asciende |cuantos |cuantas )?(?:el |la |los |las )?','',t)
 t=re.sub(r' (?:actual|actualmente|mas reciente|ultimo dato disponible)$','',t)
 years=re.findall(r'\b(?:19|20)\d\d\b',t)
 if len(years)>1:return
 if years:t=re.sub(r' (?:en |de |del |para |en el ano )?'+years[0]+r'$', '',t)
 for term in sorted(terms,key=len,reverse=True):
  if not t.startswith(term+' '):continue
  name=re.sub(r'^(?:actual )?(?:de |en |del |tiene |hay en )?(?:los |la |el )?','',t[len(term)+1:])
  ids=names.get(name,set())
  if len(ids)!=1:continue
  geo=next(iter(ids)); family=terms[term];db=engine.quant.db
  last=db.execute("select max(o.period) from obs o join series s on s.id=o.series where s.geo=? and s.family=? and s.frequency='A' and s.dataset='WDI' and s.status='published' and length(o.period)=4",(geo,family)).fetchone()[0]
  if not last:return
  year=years[0] if years else last
  spec=dict(op='query',family=family,geos=[geo],periods=[year],frequency='A',dataset='WDI')
  try:c=engine.quant.run(spec)
  except Insufficient:return
  val=c['rows'][0]['value']
  from decimal import Decimal
  fmt=lambda v:format(v,',.2f').translate(str.maketrans(',.','.,')).removesuffix(',00')
  pretty=fmt(Decimal(val))
  if Decimal(val)>=10**9 and c['unit']=='USD current':pretty=fmt(Decimal(val)/10**6)+' millones de USD'
  ans=f"{labels[family]} · {geo} · {year}\n{pretty}\n\nBanco Mundial (WDI), {c['inputs'][0]['metadata']['indicator']}."
  if not years:ans+=' Último año disponible en la base local.'
  if term in ('pib','gdp','producto interior bruto','producto interno bruto'):ans+=' Se ha tomado el PIB nominal total. También puedes pedir el PIB real o per cápita.'
  c.update(id='t1',kind='quant',question=q,answer=ans)
  return dict(question=q,status='supported',answer=ans,components=[c],mode='local_wdi',latency_seconds=time.perf_counter()-start)
from econmemory.engine import MISSING
terms.update({'pib real por habitante':'real_gdppc','pib nominal por habitante':'nominal_gdppc','pib per capita real':'real_gdppc','crecimiento del pib real':'growth','deuda del gobierno central':'central_debt','comercio exterior como porcentaje del pib':'trade'})
labels.update(central_debt='Deuda del gobierno central (% del PIB)',trade='Comercio exterior (% del PIB)')
regions={'zona euro':'EMU','eurozona':'EMU','union europea':'EUU','mundo':'WLD','europa':'EUR','asia':'ASIA','africa':'AFR','oceania':'OCE','america latina y el caribe':'LAC'}
def ranged(engine,q):
 t=norm(q.replace(',', ' y '))
 t=re.sub(r' mundial (entre [0-9]{4} y [0-9]{4}) y como se comparo con el de (.+)$',r' del mundo y \2 \1',t)
 t=t.replace(' frente al de ',' frente a ').replace(' frente a la de ',' frente a ')
 t=re.sub(r'^(?:como (?:evoluciono|ha evolucionado)|evolucion de|compara|muestra|dime|dame|cual fue|cual es) ','',t)
 t=re.sub('^(?:el |la |los |las |del )','',t)
 m=re.search(r' (?:entre |desde |de |en )?(\d{4})(?: (?:y |a |hasta |al )?(\d{4}))?$',t)
 if not m:return
 a=int(m[1]);b=int(m[2] or a)
 if not 1900<=a<=b<=2026:return
 t=t[:m.start()]
 for word in sorted(terms,key=len,reverse=True):
  if not t.startswith(word+' '):continue
  name=t[len(word)+1:]
  places=[]
  for n in re.split(' frente a | y | vs | con ',name):
   n=re.sub(r'^(?:en |de |del )?(?:la |el |los )?','',n)
   ids={regions[n]} if n in regions else names.get(n,set())
   if len(ids)!=1:break
   places.append(next(iter(ids)))
  else:
   if not places or len(places)>12:return
   family=terms[word]
   un=family=='growth' and any(x in ('EUR','ASIA','AFR','OCE') for x in places)
   if un:places=['WORLD' if x=='WLD' else x for x in places]
   spec=dict(op='query',family=family,geos=places,periods=[str(y)+('-01-01' if un else '') for y in range(a,b+1)],frequency='A',dataset='UN_AMA_2024_TABLE4' if un else 'WDI')
   try:c=engine.quant.run(spec)
   except Insufficient:return
   c.update(id='t1',kind='quant',question=q)
   ans=labels[family]+'\n'+'\n'.join(f"{r['geo']} · {r['period'][:4]} → {r['value']}" for r in c['rows'])
   c['answer']=ans
   return dict(question=q,status='supported',answer=ans,components=[c],mode='local_series')
def enrich(r):
 info=[];unknown=False
 for c in r.get('components',[]):
  for i in c.get('inputs',[]):
   m=i.get('metadata',{})
   geo=m.get('geo','')
   line=f"{m.get('geo_name',geo)} ({geo}) · {m.get('indicator')} · {m.get('unit')} · {m.get('dataset')}"
   if m.get('base_year'):line+=' · base '+str(m['base_year'])
   if m.get('method'):line+='\n'+str(m['method'])
   if m.get('source_url'):line+='\n'+m['source_url']
   if line not in info:info.append(line)
   if geo in set(regions.values())|{'WORLD','ECS','EAS','SAS','SEA','NAM','WAS','AMR'}:unknown=True
 if info:r['answer']+='\n\nSeries y fuentes\n'+'\n'.join(info)
 if unknown:
  r['answer']+='\n\nAgregado publicado por el organismo de origen. '+MISSING+' sobre la composición territorial exacta de cada año o ponderaciones adicionales que no consten en la ficha.'
  r['status']='partial'
 if r['status'] in ('partial','insufficient','pending_semantic_plan') and MISSING not in r['answer']:r['answer']+='\n\n'+MISSING
 return r
class LocalSession(Session):
 def call(self,kind,prompt,out):
  return super().call(kind,prompt_es(kind,prompt),out)
 def ask(self,question):
  start=time.perf_counter()
  result=direct(self.engine,question) or ranged(self.engine,question)
  if result is None:
   result=super().ask(question)
   if self.state['calls'] and self.state['calls'][-1]['status'] in ('error','incomplete','uncertain'):
    result['answer']='Incidencia técnica del modelo. '+self.state['calls'][-1]['result']['error']+'\n\n'+result['answer']
  else:self.state['answers'].append(result)
  enrich(result)
  result['latency_seconds']=time.perf_counter()-start
  self.save();return result
class Handler(LocalHandler):
 def do_GET(self):
  p=urlparse(self.path)
  if p.path=='/api/export' and self.allowed():
   conv=parse_qs(p.query).get('conversation',['principal'])[0]
   answers=[excel_es(x) for x in self.server.session.state['answers'] if x.get('conversation','principal')==conv]
   with tempfile.TemporaryDirectory() as d:
    name=Path(d)/'EconMemory_5_respuestas.xlsx'
    export_five(types.SimpleNamespace(state={'answers':answers}),name)
    return self.send(name.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',extra={'Content-Disposition':'attachment; filename=EconMemory_5_respuestas.xlsx'})
  if self.path=='/app.js' and self.allowed():
   js=(ROOT/'local_web/app.js').read_text(encoding='utf8')
   js=js.replace('Sin API: el motor recupera candidatos, pero no genera respuestas. Inicia el servidor con presupuesto y clave.','Sin API. Consultas directas y series locales disponibles.')
   return self.send(js.encode(),'application/javascript; charset=utf-8')
  return super().do_GET()
 def js(self,obj,code=200):
  if code==500 and not self.server.session.key:obj={'error':'Consulta fuera de la ruta local. Reinicia con clave API para usar el modelo.'}
  if code==500 and self.server.session.state['calls'] and self.server.session.state['calls'][-1]['status']!='completed':obj={'error':'API bloqueada. Revisa el último fallo y reinicia el lanzador.'}
  if code==200 and isinstance(obj,dict):
   if 'result' in obj:obj=dict(obj,result=public_es(obj['result']))
   if 'history' in obj:obj=dict(obj,history=[public_es(r) for r in obj['history']])
  return super().js(obj,code)
if __name__=='__main__':
 with HTTPServer(('127.0.0.1',8765),Handler) as server:
  try:
   import tkinter as tk
   from tkinter.simpledialog import askstring
   root=tk.Tk();root.withdraw();key=askstring('EconMemory · Consultas locales','Clave OpenAI para preguntas complejas.\nDeja vacío para consultar solo indicadores locales.',show='*',parent=root);root.destroy()
  except Exception:key=getpass.getpass('Clave API opcional: ')
  key=(key or '').strip()
  path=ROOT/'local_history'/'uax_final.json'
  if path.exists():
   old=json.loads(path.read_text())
   if any(x['status']!='completed' for x in old['calls']):
    path.rename(path.with_name('bloqueada_'+uuid.uuid4().hex+'.json'))
    print('Sesion bloqueada archivada. No se repiten llamadas.')
  server.session=LocalSession(path,key,0.50 if key else 0)
  print('EconMemory local | 127.0.0.1:8765 | Limite estimado por sesion: 0,50 USD con API')
  threading.Timer(.4,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
  server.serve_forever()
