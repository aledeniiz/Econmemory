import json
from decimal import Decimal
from pathlib import Path
from econmemory.engine import Engine,normalize_doc,validate_doc
from econmemory.catalog_prompt import catalog
from econmemory.retrieval import Retriever
from econmemory.quant import Quant,Insufficient
from econmemory.plan_refine import repair
import pytest

def leaf(g,ps,f='real_gdp'):return dict(op='query',family=f,geos=[g],periods=ps,dataset='WDI')
def task(id,s,q='consulta',dep=None,kind='quant'):return dict(id=id,kind=kind,question=q,depends_on=dep or [],spec=s)
def test_cagr_range_same_as_endpoints():
 q=Quant();a=q.run(dict(op='cagr',input=leaf('AUT',[str(y) for y in range(1983,1991)])));b=q.run(dict(op='cagr',input=leaf('AUT',['1983','1990'])));assert a['rows']==b['rows']
def test_cagr_missing_middle_still_refused():
 with pytest.raises(Insufficient):Quant().run(dict(op='cagr',input=leaf('AUT',['1950','1975','1980'])))
def test_shape_extrema_unseen():
 q=Quant();p=dict(tasks=[task('t1',leaf('CHL',['2004','2005','2006'],'inflation'))],ambiguities=[]);z,change=repair(p,'¿En qué año se registró la mayor inflación?',q);assert z['tasks'][0]['spec']['op']=='max' and change
def test_no_repair_mean():
 q=Quant();p=dict(tasks=[task('t1',leaf('CHL',['2004','2005','2006'],'inflation'))],ambiguities=[]);z,change=repair(p,'Compara la inflación media con el año de mayor producción',q);assert z==p and not change
def test_rank_shape_unseen():
 q=Quant();t=[task('t1',leaf('AUT',['1999'],'growth')),task('t2',leaf('FIN',['1999'],'growth')),task('t3',{'reason':'no ranking'},'orden', ['t1','t2'],'missing')];p=dict(tasks=t,ambiguities=[]);z,change=repair(p,'Ordena estos países de menor a mayor crecimiento',q);assert z['tasks'][0]['spec']['descending'] is False and change

def test_quote_format_only():
 pkt={'evidence':[dict(ref='E001',text='The central bank’s policy\n  was restricted.',event_start=1930,event_end=1933)]};raw={'claims':[dict(text='La política estaba limitada.',evidence=[dict(ref='E001',quote="The central bank's policy was restricted.")])],'unknown':[]};n=normalize_doc(raw,pkt,[1931]);assert n['claims'][0]['evidence'][0]['quote'] in pkt['evidence'][0]['text'];assert n['claims'][0]['quote_repairs'];assert validate_doc(raw,pkt,'q',[1931],lambda *a:json.dumps({'verdicts':[{'id':'c1','supported':False}]}))['status']=='insufficient';raw['claims'][0]['evidence'][0]['quote']='The central bank’s policy was unlimited.';assert not normalize_doc(raw,pkt,[1931])['claims']
def test_no_cross_time_format_repair():
 pkt={'evidence':[dict(ref='E001',text='The bank\n increased rates.',event_start=2024,event_end=2024)]};raw={'claims':[dict(text='Subida de tipos.',evidence=[dict(ref='E001',quote='The bank increased rates.')])],'unknown':[]};assert not normalize_doc(raw,pkt,[2008])['claims']
def test_catalog_definitions_and_full_geographies():
 q=Quant();cat=catalog(q);assert 'Exports of goods and services current USD' in cat and 'modeled ILO estimate' in cat;assert all(g+':' in cat for g in q.geos)
def test_supplement_never_evicts_base():
 r=Retriever();needs=[dict(query='Ireland 2008 guarantee bank liabilities policy',years=[2008])];r.supplement=False;base=r.packet(needs);r.supplement=True;plus=r.packet(needs);assert plus['evidence'][:len(base['evidence'])]==base['evidence'];assert plus['used_bytes']<=base['budget_bytes']+5000
