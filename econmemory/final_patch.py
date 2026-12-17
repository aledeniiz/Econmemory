"""Conservative final repairs: explicit metric, operation and country/year only."""
from pathlib import Path
import json,re
from .plan_refine import norm
from .quant import Insufficient
R=Path(__file__).resolve().parents[1]
def countries(question,quant):
 q=norm(question);matches=[]
 for code,names in json.loads((R/'data/iso_names_es.json').read_text()).items():
  if code not in quant.geos:continue
  for name in names:
   n=norm(name)
   if len(n)<4:continue
   for m in re.finditer(r'\b'+re.escape(n)+r'\b',q):matches.append((m.start(),m.end(),code))
 # Longest overlapping country name wins (e.g. República Democrática del Congo).
 chosen=[]
 for x in sorted(matches,key=lambda z:(-(z[1]-z[0]),z[0])):
  if not any(x[0]<y[1] and x[1]>y[0] for y in chosen):chosen.append(x)
 return list(dict.fromkeys(x[2] for x in sorted(chosen)))
def explicit_fallback(plan,question,quant):
 if len(plan['tasks'])!=1 or plan['tasks'][0]['kind']!='missing':return plan,[]
 q=norm(question);years=re.findall(r'\b(?:19|20)\d\d\b',q)
 if len(set(years))!=1 or re.search(r'\b(mensual|trimestral|subyacente|armonizad\w*|estimad\w*|pronostic\w*|contrafactual|sin |excluy\w*|ajustad\w*)\b',q):return plan,[]
 gs=countries(question,quant);y=years[0]
 def leaf(f,g):return dict(op='query',family=f,geos=[g],periods=[y],frequency='A',dataset='WDI')
 n=None
 # Only unqualified annual national headline CPI with explicit signed p.p. comparison.
 if len(gs)==2 and re.search(r'\b(inflacion .*ipc|ipc .*inflacion)\b',q) and ('puntos porcentuales' in q) and re.search(r'\b(respecto a|respecto de|frente a)\b',q) and not re.search(r'\b(eurostat|fred|fmi|imf|ocde|oecd|bce|cepal)\b',q):
  n=dict(op='difference',left=leaf('inflation',gs[0]),right=leaf('inflation',gs[1]))
 # Both gross flows of goods AND services, same country and current dollars.
 if len(gs)==1 and re.search(r'\b(cociente|ratio)\b',q) and 'bienes y servicios' in q and ('dolares corrientes' in q or 'usd corrientes' in q) and not re.search(r'\b(constante\w*|real|net\w*|invers\w*|intercambi\w*|eurostat|fred|fmi|imf|ocde|oecd|bce|cepal)\b',q):
  a=re.search(r'\bexportaciones\b',q);b=re.search(r'\bimportaciones\b',q)
  if a and b:
   f1,f2=('exports_value','imports_value') if a.start()<b.start() else ('imports_value','exports_value')
   n=dict(op='ratio',left=leaf(f1,gs[0]),right=leaf(f2,gs[0]))
 if n is None:return plan,[]
 try:quant.run(n)
 except Insufficient:return plan,[]
 t=plan['tasks'][0];plan=dict(plan,tasks=[dict(t,kind='quant',question=question,spec=n)],ambiguities=[])
 return plan,[{'task':t['id'],'kind':'explicit_local_coverage_verified','ast':n}]

def redundant_numeric_unknown(text,parts,quant):
 """Only suppress explicit lack of the same annual numeric observations
 already supplied in verified sibling calculations. Keep all causal caveats."""
 q=norm(str(text))
 if not re.search(r'\b(no (?:se )?(?:proporcion|especific|inclu|dan|aport|contienen|figuran|permit)|faltan|sin datos)',q):return False
 if re.search(r'\b(causa\w*|mecanismo\w*|efecto\w*|estim\w*|explic\w*|sector\w*|impacto\w*|contrafactual\w*|cuantific\w*|fuente distinta|metodolog\w*)\b',q):return False
 ys=set(re.findall(r'\b(?:19|20)\d\d\b',q))
 gs=set(countries(text,quant))
 if not ys or not gs:return False
 family='inflation' if 'inflacion' in q and 'ipc' in q else 'growth' if 'crecimiento' in q and 'real' in q else None
 if family is None:return False
 obs=set()
 for p in parts:
  if p.get('status')!='verified_calculation':continue
  for x in p.get('inputs',[]):
   if x.get('metadata',{}).get('family')==family and x.get('metadata',{}).get('frequency')=='A':obs.add((x['geo'],x['period']))
 return all((g,y) in obs for g in gs for y in ys)
