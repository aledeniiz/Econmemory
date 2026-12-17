from pathlib import Path
import json,uuid,hashlib,importlib.util
from .engine import Engine,R
spec=importlib.util.spec_from_file_location('c17_transport',R/'baseline/C16/runner.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
MODEL=transport.MODEL
class Session:
 def __init__(self,path='c20_session.json',key=None,budget_usd=0,engine=None):
  if not 0<=budget_usd<=5:raise ValueError('Presupuesto entre 0 y 5 USD')
  self.path=Path(path);self.key=key;self.budget=budget_usd;self.engine=engine or Engine();self.state=json.loads(self.path.read_text()) if self.path.exists() else dict(version='C20',model=MODEL,calls=[],answers=[],pricing_basis='Inherited C16 tariffs; estimates, not invoice. Verify current rates before API.')
  if self.state['version']!='C20' or self.state['model']!=MODEL:raise ValueError('Checkpoint incompatible')
  for r in self.state['calls']:
   if r['status']=='running':r['status']='uncertain';r['result']={'error':'Interrupted; manual review required; no retry'}
  self.save()
 def save(self):
  self.state['budget_usd']=self.budget;self.state['estimated_cost_usd']=sum(r.get('actualUnits') or 0 for r in self.state['calls'])*transport.UNIT_USD;self.path.parent.mkdir(parents=True,exist_ok=True);p=self.path.with_suffix('.tmp');p.write_text(json.dumps(self.state,ensure_ascii=False));p.replace(self.path)
 def call(self,kind,prompt,out):
  if not self.key or self.budget<=0:raise RuntimeError('API no habilitada')
  h=hashlib.sha256((MODEL+kind+prompt).encode()).hexdigest()
  for r in self.state['calls']:
   if r['promptHash']==h:
    if r['status']=='completed':return r['result']['answer']
    raise RuntimeError('Petición previa fallida o incierta; no se repite')
  if any(r['status'] in ('error','uncertain','incomplete') for r in self.state['calls']):raise RuntimeError('Lote bloqueado por fallo previo; revise el registro')
  x=dict(seq=len(self.state['calls']),case_id=self.case,arm=kind,question=self.question,prompt=prompt,prompt_hash=h,effort='none',max_output=out);r=transport.make_row(x)
  if (transport.spent_reserved(self.state['calls'])+r['reserveUnits'])*transport.UNIT_USD>self.budget:raise RuntimeError('Presupuesto estimado agotado antes de llamar')
  r['status']='running';self.state['calls'].append(r);self.save();r.update(transport.request_one(r,self.key));self.save()
  if r['status']!='completed':raise RuntimeError(r['result']['error'])
  return r['result']['answer']
 def ask(self,question):
  self.case=str(uuid.uuid4());self.question=question;r=self.engine.answer(question,self.call if self.key and self.budget else None);self.state['answers'].append(r);self.save();return r
