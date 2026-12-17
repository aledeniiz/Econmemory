"""Conservative AST shape repair; no guessing data or translating arbitrary questions."""
from copy import deepcopy
import re,unicodedata
from .quant import Insufficient

def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def repair(p,question,quant):
 p=deepcopy(p);tasks=p['tasks'];changes=[];q=norm(question)
 # A rank with identical scalar leaves and explicit dependent ranking request can be folded safely.
 if len(tasks)>=2 and re.search(r'\b(orden\w*|ranking|clasifica\w*)\b',q):
  fold=tasks[:-1] if tasks[-1]['kind']=='missing' and set(tasks[-1]['depends_on'])=={t['id'] for t in tasks[:-1]} else tasks
  leaves=[t['spec'] for t in fold]
  if len(fold)>=2 and all(t['kind']=='quant' and not t['depends_on'] for t in fold) and all(x.get('op')=='query' and len(x.get('geos',[]))==1 and len(x.get('periods',[]))==1 for x in leaves):
   base={k:v for k,v in leaves[0].items() if k!='geos'};gs=[x['geos'][0] for x in leaves]
   if len(set(gs))==len(gs) and all({k:v for k,v in x.items() if k!='geos'}==base for x in leaves) and ('mayor a menor' in q or 'menor a mayor' in q):
    n={'op':'rank','input':dict(base,geos=gs),'descending':'mayor a menor' in q}
    try:quant.run(n)
    except Insufficient:pass
    else: p['tasks']=[dict(fold[0],kind='quant',depends_on=[],spec=n,question=question)];changes.append('rank: hojas idénticas y dirección explícita');return p,changes
 if len(tasks)==1 and tasks[0]['kind']=='quant' and tasks[0]['spec'].get('op')=='rank' and ('menor a mayor' in q or 'mayor a menor' in q):
  n=dict(tasks[0]['spec'],descending='mayor a menor' in q)
  if n!=tasks[0]['spec']:
   try:quant.run(n)
   except Insufficient:pass
   else:tasks[0]['spec']=n;changes.append('rank: dirección explícita')
 # A single-series return when the question explicitly requests an extremum and year.
 if len(tasks)==1 and tasks[0]['kind']=='quant' and tasks[0]['spec'].get('op')=='query':
  s=tasks[0]['spec'];is_multi=len(s.get('periods',[]))>1 or 'start' in s and 'end'in s and str(s['start'])!=str(s['end']);maximum=bool(re.search(r'\b(maximo|mayor)\b',q));minimum=bool(re.search(r'\b(minimo|menor)\b',q))
  if is_multi and len(s.get('geos',[]))==1 and re.search(r'\b(ano|periodo|fecha)\b',q) and maximum!=minimum and not re.search(r'\b(media|promedio|variacion|diferencia|compar[ae]|ratio)\b',q):
   n={'op':'max' if maximum else 'min','input':s}
   try:quant.run(n)
   except Insufficient:pass
   else:tasks[0]['spec']=n;changes.append('extremo explícito: valor y periodo')
 # A dependent task asks only for the period already yielded by min/max; preserve trace, drop redundant refusal only.
 if len(tasks)==2 and tasks[0]['kind']=='quant' and tasks[0]['spec'].get('op') in ('min','max') and tasks[1]['depends_on']==[tasks[0]['id']] and tasks[1]['kind'] in ('quant','missing') and 'op' not in tasks[1]['spec']:
  second=norm(tasks[1]['question'])
  if re.match(r'^\s*\W*(en que (ano|periodo|fecha)|cual fue el (ano|periodo))\b',second) and not re.search(r'\b(otra|otro|diferencia|comparacion|causas)\b',second):
   try:out=quant.run(tasks[0]['spec'])
   except Insufficient:pass
   else:
    if len(out['rows'])==1 and 'period' in out['rows'][0]:p['tasks']=tasks[:1];changes.append('periodo de extremo ya presente')
 return p,changes
