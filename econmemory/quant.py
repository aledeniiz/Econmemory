"""Closed AST; no model-generated SQL or arithmetic."""
from pathlib import Path
from decimal import Decimal,localcontext
import sqlite3
ROOT=Path(__file__).resolve().parents[1]
class Insufficient(ValueError):pass
class Quant:
 def __init__(self,path=ROOT/'data/economics.sqlite'):
  self.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True);self.db.row_factory=sqlite3.Row;self.db.execute('pragma query_only=ON')
  self.families={r[0] for r in self.db.execute('select distinct family from series')};self.geos={r[0] for r in self.db.execute('select distinct geo from series')}
 def catalog(self):return [dict(r) for r in self.db.execute('select family,dataset,unit,frequency,base_year,count(*) n from series group by family,dataset,unit,frequency,base_year')]
 def result(self,rows,unit,inputs,expr):return dict(status='verified_calculation',rows=rows,unit=unit,inputs=list({(r['series'],r['period']):r for r in inputs}.values()),expression=expr,verification='Deterministic calculation from downloaded snapshot, conditional on plan interpretation')
 def run(self,n,depth=0):
  if depth>8 or not isinstance(n,dict):raise Insufficient('Plan inválido o excesivamente profundo')
  op=n.get('op')
  if op=='query':return self.query(n)
  if op not in {'mean','min','max','sum','delta','percent_change','cagr','compound','rank','difference','ratio','add','multiply'} or set(n)-{'op','input','left','right','limit','descending'}:raise Insufficient('Operación o campos no admitidos')
  if op in {'difference','ratio','add','multiply'}:
   a=self.run(n.get('left'),depth+1);b=self.run(n.get('right'),depth+1)
   if len(a['rows'])!=1 or len(b['rows'])!=1:raise Insufficient('Se requieren operandos escalares')
   x,y=Decimal(a['rows'][0]['value']),Decimal(b['rows'][0]['value']);ua,ub=a['unit'],b['unit']
   if op in ('difference','add') and ua!=ub:raise Insufficient('Unidades incompatibles')
   if op=='difference':v=x-y;u='percentage points' if ua.startswith('%') else ua
   elif op=='add':v=x+y;u=ua
   elif op=='ratio':
    if y==0:raise Insufficient('División por cero')
    if ua!=ub and not(ub=='persons' and ('USD' in ua or 'international $' in ua)):raise Insufficient('Ratio dimensional no admitido')
    v=x/y;u='ratio' if ua==ub else ua+'/person'
   else:
    if ua!='ratio' and ub!='ratio':raise Insufficient('Multiplicación dimensional no admitida')
    v=x*y;u=ua if ub=='ratio' else ub
   return self.result([dict(value=str(v),left=a['rows'][0],right=b['rows'][0])],u,a['inputs']+b['inputs'],n)
  a=self.run(n.get('input'),depth+1);rs=a['rows'];unit=a['unit'];groups={}
  for r in rs:groups.setdefault(r.get('geo',''),[]).append(r)
  if not rs:raise Insufficient('Sin datos')
  out=[]
  if op=='rank':
   if len({r.get('period') for r in rs})!=1 or len(groups)!=len(rs):raise Insufficient('Ranking requiere un periodo común y un valor por territorio')
   limit=n.get('limit',len(rs));descending=n.get('descending',True)
   if type(limit)!=int or limit<1 or type(descending)!=bool:raise Insufficient('Orden/límite inválido')
   out=[dict(r,rank=i+1) for i,r in enumerate(sorted(rs,key=lambda r:Decimal(r['value']),reverse=descending)[:limit])]
  else:
   for geo,rr in groups.items():
    unit=a['unit'];rr=sorted(rr,key=lambda r:r.get('period',''));vs=[Decimal(r['value']) for r in rr]
    if op=='mean':v=sum(vs)/len(vs)
    elif op=='sum':
     if unit.startswith('%') or 'index' in unit:raise Insufficient('No se suman porcentajes ni índices')
     v=sum(vs)
    elif op in ('min','max'):
     out.append(dict((min if op=='min' else max)(rr,key=lambda r:Decimal(r['value'])),operation=op));continue
    elif op=='compound':
     if not unit.startswith('% annual'):raise Insufficient('Capitalización exige tasas anuales')
     v=Decimal(1)
     for x in vs:
      if x < -100:raise Insufficient('Tasa inferior a -100%')
      v*=1+x/100
     v=(v-1)*100;unit='% cumulative'
    else:
     if len(vs)!=2 and not (op=='cagr' and len(vs)>2 and all(len(r.get('period',''))==4 for r in rr)) :raise Insufficient('Se requieren exactamente dos extremos')
     # All requested observations were checked above. A CAGR uses the first and last endpoints.
     if op=='cagr' and len(vs)>2:rr=[rr[0],rr[-1]];vs=[vs[0],vs[-1]]
     if op=='delta':v=vs[-1]-vs[0];unit='percentage points' if unit.startswith('%') else unit
     elif op=='percent_change':
      if vs[0]==0:raise Insufficient('Base cero')
      v=(vs[-1]/vs[0]-1)*100;unit='% change'
     else:
      if any(len(r.get('period',''))!=4 for r in rr) or vs[0]<=0 or vs[-1]<=0:raise Insufficient('CAGR exige años y valores positivos')
      years=int(rr[-1]['period'])-int(rr[0]['period'])
      if years<=0:raise Insufficient('CAGR exige años distintos')
      with localcontext() as ctx:ctx.prec=28;v=((vs[-1]/vs[0])**(Decimal(1)/years)-1)*100
      unit='% CAGR'
    out.append(dict(geo=geo,value=str(v),periods=[r.get('period') for r in rr],n=len(rr)))
  return self.result(out,unit,a['inputs'],n)
 def query(self,n):
  if set(n)-{'op','family','geos','periods','start','end','frequency','unit','base_year','dataset','allow_estimates'}:raise Insufficient('Campos de consulta inválidos')
  f=n.get('family');gs=n.get('geos');freq=n.get('frequency','A')
  if f not in self.families or not isinstance(gs,list) or not gs or len(gs)>300 or len(set(gs))!=len(gs) or any(g not in self.geos for g in gs):raise Insufficient('Indicador/territorio no disponible')
  if freq not in ('A','Q','M','D','5Y'):raise Insufficient('Frecuencia inválida')
  ps=n.get('periods')
  if ps is None:
   if freq!='A':raise Insufficient('Rangos automáticos sólo anuales')
   try:a=int(n['start']);b=int(n['end'])
   except (ValueError,TypeError,KeyError):raise Insufficient('Periodo ausente')
   if not 1900<=a<=b<=2026:raise Insufficient('Periodo fuera de cobertura')
   ps=[str(y) for y in range(a,b+1)]
  if not isinstance(ps,list) or not ps or len(ps)>5000 or any(not isinstance(p,str) or len(p)>10 for p in ps) or len(set(ps))!=len(ps):raise Insufficient('Periodos inválidos')
  candidates={}
  for g in gs:
   sql='select * from series where family=? and geo=? and frequency=?';params=[f,g,freq]
   for k in ('dataset','unit','base_year'):
    if k in n:sql+=' and '+k+' is ?';params.append(n[k])
   ss=[]
   for r in self.db.execute(sql,params):
    s=dict(r)
    if s['status']=='estimate_status_unknown' and n.get('allow_estimates') is not True:continue
    rows=[dict(x) for x in self.db.execute('select series,period,value from obs where series=? and period in ('+','.join('?'*len(ps))+') order by period',[s['id'],*ps])]
    if len(rows)==len(ps):ss.append((s,rows))
   candidates[g]=ss
  def sig(s):return tuple(s[k] for k in ('dataset','indicator','unit','frequency','base_year'))
  common=None
  for g in gs:
   z={sig(s) for s,v in candidates[g]};common=z if common is None else common&z
  if not common:raise Insufficient('No existe una definición común con todos los periodos exactos; sin interpolación')
  priority={'WDI':0,'EUROSTAT':1,'UN_WPP2024':2,'MPD2020':3,'MPD2020_REGIONS':3,'FRED':4,'OECD':5,'IMF':6};ss=sorted(common,key=lambda s:(priority.get(s[0],20),str(s)))
  if len(ss)>1 and priority.get(ss[0][0],20)==priority.get(ss[1][0],20):raise Insufficient('Varias definiciones: especifique dataset/unidad/base')
  out=[];inputs=[];sources=[]
  for g in gs:
   s,rows=next((s,v) for s,v in candidates[g] if sig(s)==ss[0]);sources.append(s)
   for r in rows:
    record=dict(r,geo=g,value=str(Decimal(str(r['value']))));out.append(record);inputs.append(dict(record,metadata=s))
  return dict(self.result(out,ss[0][2],inputs,n),selected_series=sources)
