from pathlib import Path
from decimal import Decimal
import sqlite3,json
import pytest
from econmemory.quant import Quant,Insufficient
from econmemory.engine import Engine,validate_plan,normalize_doc,validate_doc,parse_json,MISSING
from econmemory.retrieval import Retriever
@pytest.fixture
def q(tmp_path):
 from build import SCHEMA
 p=tmp_path/'fixture.sqlite';db=sqlite3.connect(p);db.executescript(SCHEMA)
 for g,m in [('AAA',1),('BBB',2)]:
  for fam,u,vs in [('real_gdp','USD constant 2015',[100*m,110*m,121*m]),('population','persons',[10,11,12]),('inflation','% annual',[10,20,-10])]:
   sid=g+fam;db.execute('insert into series values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(sid,g,g,fam,fam,u,'A',2015 if fam=='real_gdp' else None,'WDI','https://fixture.test','fixture','test fixture','published'));db.executemany('insert into obs values(?,?,?)',[(sid,str(2000+i),v) for i,v in enumerate(vs)])
 db.commit();db.close();return Quant(p)
def leaf(f='real_gdp',gs=None,ps=None):return dict(op='query',family=f,geos=gs or ['AAA'],periods=ps or ['2000'])
def val(r):return Decimal(r['rows'][0]['value'])
def test_source_trace(q):
 r=q.run(leaf());assert val(r)==100;assert r['inputs'][0]['metadata']['source_url']=='https://fixture.test'
@pytest.mark.parametrize('bad',[dict(leaf(),periods=['1999']),dict(leaf(),dataset='NO_SOURCE'),dict(leaf(),frequency='M'),dict(leaf(),unit='EUR'),dict(leaf(),family='GDP;DROP TABLE obs')])
def test_refuses_missing_or_incompatible(q,bad):
 with pytest.raises(Insufficient):q.run(bad)
@pytest.mark.parametrize('op,expected',[('mean',Decimal(331)/3),('min',100),('max',121),('sum',331)])
def test_aggregations(q,op,expected):assert val(q.run(dict(op=op,input=leaf(ps=['2000','2001','2002']))))==expected
@pytest.mark.parametrize('op,expected',[('delta',21),('percent_change',21),('cagr',10)])
def test_two_extremes(q,op,expected):assert abs(val(q.run(dict(op=op,input=leaf(ps=['2000','2002']))))-expected)<Decimal('1e-20')
def test_compound_two_geos(q):
 r=q.run(dict(op='compound',input=leaf('inflation',['AAA','BBB'],['2000','2001','2002'])));assert all(Decimal(x['value'])==Decimal('18.8') for x in r['rows'])
def test_rank(q):assert q.run(dict(op='rank',input=leaf(gs=['AAA','BBB'])))['rows'][0]['geo']=='BBB'
def test_pp(q):assert q.run(dict(op='delta',input=leaf('inflation',ps=['2000','2001'])))['unit']=='percentage points'
def test_ratio_gdp_population(q):
 r=q.run(dict(op='ratio',left=leaf(),right=leaf('population')));assert val(r)==10 and r['unit'].endswith('/person')
def test_no_unit_mix(q):
 with pytest.raises(Insufficient):q.run(dict(op='difference',left=leaf(),right=leaf('population')))
def test_no_zero_division(q):
 zero=dict(op='difference',left=leaf(),right=leaf())
 with pytest.raises(Insufficient):q.run(dict(op='ratio',left=leaf(),right=zero))
def test_negative_cagr(q):
 with pytest.raises(Insufficient):q.run(dict(op='cagr',input=leaf('inflation',ps=['2000','2002'])))
def test_no_arbitrary_sql(q):
 with pytest.raises(Insufficient):q.run(dict(op='sql',sql='drop table obs'))
def test_no_sum_rates(q):
 with pytest.raises(Insufficient):q.run(dict(op='sum',input=leaf('inflation')))
def test_temporal():
 assert not Retriever.compatible(dict(event_start=2024,event_end=2024,event_years=[2008]),[2008]);assert not Retriever.compatible(dict(event_start=1973,event_end=1974),[1929,2008]);assert Retriever.compatible(dict(event_start=2007,event_end=2011),[2008])
def packet():return dict(evidence=[dict(ref='E001',text='The gold standard constrained monetary policy.',event_start=1929,event_end=1933)])
def response():return dict(claims=[dict(text='El oro limitaba la política.',evidence=[dict(ref='E001',quote='gold standard constrained monetary policy')])],unknown='Faltan cifras')
def test_format_repair():assert parse_json('```json\n{"claims":[]}\n```')=={'claims':[]}
def test_quote_salvage():
 x=response();x['claims'].append(dict(text='unsupported',evidence=[]));r=normalize_doc(x,packet(),[1929]);assert len(r['claims'])==1 and len(r['rejected'])==1
@pytest.mark.parametrize('ref,quote',[('E999','gold standard constrained monetary policy'),('E001','invented quote not in original')])
def test_fabricated_refs_rejected(ref,quote):
 x=response();x['claims'][0]['evidence']=[dict(ref=ref,quote=quote)];assert not normalize_doc(x,packet(),[1929])['claims']
def test_semantic_audit_missing_verdict_denies():
 assert validate_doc(response(),packet(),'q',[1929],lambda *a:json.dumps({'verdicts':[]}))['status']=='insufficient'
def test_cycle():
 with pytest.raises(Insufficient):validate_plan(dict(tasks=[dict(id='t1',kind='quant',question='q',depends_on=['t1'],spec=leaf())],ambiguities=[]))
def test_raw_original_calculation():
 raw=json.loads((Path(__file__).resolve().parents[1]/'data/raw/wdi_FP.CPI.TOTL.ZG.json').read_text())[1];vs=[Decimal(str(x['value'])) for x in raw if x['countryiso3code']=='FRA' and '2003'<=x['date']<='2007'];r=Quant().run(dict(op='mean',input=dict(op='query',family='inflation',geos=['FRA'],start='2003',end='2007')));assert val(r)==sum(vs)/len(vs)
def test_semantic_contract_is_not_live_api():
 p=dict(tasks=[dict(id='t1',kind='quant',question='dato',depends_on=[],spec=dict(op='query',family='growth',geos=['CHL'],periods=['2001']))],ambiguities=[]);calls=[]
 def fake(kind,prompt,out):calls.append(kind);return json.dumps(p)
 r=Engine().answer('Dime la tasa a la que creció la economía chilena en 2001.',fake);assert calls==['plan'] and r['status']=='supported'
def test_partial_survives():
 p=dict(tasks=[dict(id='t1',kind='quant',question='válido',depends_on=[],spec=dict(op='query',family='population',geos=['ARG'],periods=['2011'])),dict(id='t2',kind='missing',question='sin fuente',depends_on=[],spec={'reason':'falta evidencia'})],ambiguities=[]);r=Engine().answer('dos partes',plan=p);assert r['status']=='partial' and r['components'][0]['status']=='verified_calculation'
def test_local_has_no_network_or_fake_numeric(monkeypatch):
 import socket,urllib.request
 def fail(*a,**k):raise AssertionError('Network forbidden')
 monkeypatch.setattr(socket,'create_connection',fail);monkeypatch.setattr(urllib.request,'urlopen',fail);r=Engine().answer('¿Cuál fue la población de Italia en 2012?');assert r['status']=='pending_semantic_plan' and not r['components'] and r['answer'].startswith(MISSING)
def test_ingest_formats(tmp_path,monkeypatch):
 import ingest,pandas as pd
 from pypdf import PdfWriter
 from build import SCHEMA
 root=tmp_path/'project';(root/'data/raw').mkdir(parents=True);db=sqlite3.connect(root/'data/economics.sqlite');db.executescript(SCHEMA);db.close();(root/'data/chunks.jsonl').touch();monkeypatch.setattr(ingest,'ROOT',root)
 df=pd.DataFrame([dict(geo='ZZZ',family='population',indicator='population',unit='persons',frequency='A',period='2001',value=1234)])
 p=tmp_path/'a.csv';df.to_csv(p,index=False);ingest.ingest(p,'data','https://fixture.test')
 p=tmp_path/'a.xlsx';df.assign(period='2002').to_excel(p,index=False);ingest.ingest(p,'data','https://fixture.test')
 p=tmp_path/'a.sqlite';db=sqlite3.connect(p);df.assign(period='2003').to_sql('observations',db,index=False);db.close();ingest.ingest(p,'data','https://fixture.test')
 p=tmp_path/'a.txt';p.write_text('Source fixture only. '*30);assert ingest.ingest(p,'document','https://fixture.test')['chunks']>0
 p=tmp_path/'a.pdf';pdf=PdfWriter();pdf.add_blank_page(width=200,height=200);pdf.write(p);ingest.ingest(p,'document','https://fixture.test');db=sqlite3.connect(root/'data/economics.sqlite');assert db.execute('select count(*) from obs').fetchone()[0]==3
def test_semantic_catalog_includes_un_regions():
 e=Engine();row=e.quant.db.execute("select geo,geo_name from series where geo like 'UN_%' limit 1").fetchone();assert row is not None
 plan=dict(tasks=[dict(id='t1',kind='missing',question='q',depends_on=[],spec={'reason':'fixture'})],ambiguities=[])
 def fake(kind,prompt,out):assert row['geo'] in prompt and row['geo_name'] in prompt;return json.dumps(plan)
 assert e.answer('región de ejemplo',fake)['status']=='insufficient'
