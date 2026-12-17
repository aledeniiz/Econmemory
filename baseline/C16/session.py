"""Private, resumable local-first session. Network calls are opt-in only."""
import json,hashlib,csv,os,uuid
from pathlib import Path
from datetime import datetime,timezone
from engine import Engine
from runner import request_one,reserve,make_row,MODEL,UNIT_USD,spent_reserved
def now():return datetime.now(timezone.utc).isoformat()
class Halt(RuntimeError):pass
class Session:
 def __init__(self,path='econmemory_c16_session.json',key=None,budget_usd=0,engine=None):
  if not 0<=budget_usd<=.25:raise ValueError('Presupuesto local en [0,0.25] USD')
  if budget_usd and not key:raise ValueError('La clave es necesaria solo para habilitar Luna')
  self.path=Path(path);self.key=key;self.budget=budget_usd;self.engine=engine or Engine()
  if self.path.exists():
   self.state=json.loads(self.path.read_text())
   if self.state['model']!=MODEL or self.state['version']!='C16':raise Halt('Checkpoint incompatible')
   for r in self.state['calls']:
    if r['status']=='running':r['status']='uncertain';r['result']={'error':'Interrumpida; no se repite automáticamente.'}
  else:self.state={'version':'C16','model':MODEL,'calls':[],'answers':[]}
  self.save()
 def save(self):
  self.state['budgetUsd']=self.budget
  self.state['reservedOrMeasuredUsd']=spent_reserved(self.state['calls'])*UNIT_USD
  self.state['actualMeasuredUsd']=sum(r['actualUnits'] or 0 for r in self.state['calls'])*UNIT_USD
  self.state['lastUpdatedAt']=now()
  self.path.parent.mkdir(parents=True,exist_ok=True)
  tmp=self.path.with_suffix('.tmp');tmp.write_text(json.dumps(self.state,ensure_ascii=False,indent=2));tmp.replace(self.path)
 def call(self,kind,prompt,out):
  if not self.key or not self.budget:raise Halt('Luna no habilitada')
  h=hashlib.sha256(prompt.encode()).hexdigest()
  for r in self.state['calls']:
   if r['promptHash']==h:
    if r['status']=='completed':return r['result']['answer']
    raise Halt('Una petición equivalente falló o es incierta; no se repite.')
  if any(r['status'] in ('uncertain','error','incomplete') for r in self.state['calls']):raise Halt('Lote bloqueado por una llamada previa; revise el registro local')
  x={'seq':len(self.state['calls']),'case_id':self.case,'arm':kind,'question':self.question,'prompt':prompt,'prompt_hash':h,'effort':'none','max_output':out}
  r=make_row(x)
  if (spent_reserved(self.state['calls'])+r['reserveUnits'])*UNIT_USD>self.budget:raise Halt('Tope local estimado alcanzado')
  r['status']='running';r['startedAt']=now();self.state['calls'].append(r);self.save()
  r.update(request_one(r,self.key));self.save()
  if r['status']!='completed':raise Halt(r['result']['error'])
  return r['result']['answer']
 def ask(self,question):
  self.case=str(uuid.uuid4());self.question=question
  result=self.engine.answer(question,self.call if self.key and self.budget>0 else None)
  record={'caseId':self.case,'timestamp':now(),**result}
  self.state['answers'].append(record);self.save()
  return record
 def export_excel_csv(self,path='EconMemory_5_respuestas.csv',count=5):
  # UTF-8 BOM, semicolon separator, multiline fields, no spreadsheet injection.
  def safe(s):
   s=str(s)
   return "'"+s if s.startswith(('=','+','-','@','\t','\r')) else s
  def refs(c):
   out=[f"{r['ref']}: {r['id']} | {r['title']} | página {r['page']} | {r['url']}" for r in c.get('citations',[])]
   for s in c.get('series',[]):out.append(f"{s['series_id']} | {s['geo_id']} | {s['indicator']} | {s['unit']} | {s['frequency']} | base {s['base_year']} | "+'; '.join(s['source_urls']))
   if c.get('components'):
    for p in c['components']:out.extend(refs(p))
   return out
  with open(path,'w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f,delimiter=';');w.writerow(['Nº','Pregunta','Respuesta completa','Estado','Referencias','Latencia local (s)','ID de traza'])
   # Export last five actually asked, leave blank slots if fewer than five.
   for i,a in enumerate(self.state['answers'][-count:],1):
    cs=a['components'];w.writerow([i,*map(safe,[a['question'],'\n\n'.join(c['answer'] for c in cs),'; '.join(c['status'] for c in cs),'\n'.join(dict.fromkeys(r for c in cs for r in refs(c))),a['wall_seconds'],a['caseId']])])
   for i in range(len(self.state['answers'][-count:])+1,count+1):w.writerow([i,'','','','','',''])
  return Path(path)
def display(a):
 for c in a['components']:
  print(c['answer'])
  for ref in c.get('citations',[]):print(f"[{ref['ref']}] {ref['title']} · página {ref['page']} · {ref['id']} · {ref['url']}")
  print()
 print(f"Latencia: {a['wall_seconds']:.2f} s")
