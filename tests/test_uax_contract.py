"""UAX acceptance checks, using deterministic test doubles; never calls an external model."""
import json
from types import SimpleNamespace
from econmemory.engine import Engine,MISSING
from export import export_five
def task(i,kind,spec):
 return dict(id=i,kind=kind,question='Subtarea '+i,depends_on=[],spec=spec)
def plan(*tasks):return {'tasks':list(tasks),'ambiguities':[]}
def doc_engine():
 e=Engine()
 # Real citation character check and audit pathway, with controlled documentary fixture.
 e._retriever=SimpleNamespace(packet=lambda needs:{'evidence':[dict(ref='E001',title='Documento de prueba',text='gold standard constrained monetary policy',url='https://fixture.test/original',page=1,event_years=[1929],event_start=1929,event_end=1929)]})
 return e
def doc():return task('t1','doc',{'query':'gold standard','years':[1929]})
def answer_fixture(claims,unknown=(),verdicts=()):
 def call(kind,prompt,max_output):
  if kind=='answer':return json.dumps(dict(claims=claims,unknown=list(unknown)))
  if kind=='verify':return json.dumps(dict(verdicts=list(verdicts)))
  raise AssertionError(kind)
 return call
def good():return dict(text='El patrón oro limitaba la política monetaria.',evidence=[dict(ref='E001',quote='gold standard constrained monetary policy')])
def bad():return dict(text='HECHO NO VALIDADO',evidence=[dict(ref='E404',quote='sin fuente existente')])
def test_literal_total_missing():
 r=Engine().answer('Pregunta no respondible.',plan=plan(task('t1','missing',{'reason':'Falta información'})))
 assert r['status']=='insufficient' and r['answer'].startswith(MISSING+'.')
def test_literal_for_partial_rejection_without_unknown():
 r=doc_engine().answer('Pregunta histórica',call=answer_fixture([good(),bad()],verdicts=[dict(id='c1',supported=True)]),plan=plan(doc()))
 assert r['status']=='partial' and MISSING+'.' in r['answer'] and 'HECHO NO VALIDADO' not in r['answer']
 assert '[t1:E001]' in r['answer'] and len(r['components'][0]['citations'])==1
def test_literal_for_all_claims_rejected():
 r=doc_engine().answer('Pregunta histórica',call=answer_fixture([bad()]),plan=plan(doc()))
 assert r['status']=='insufficient' and r['answer'].startswith(MISSING+'.') and 'HECHO NO VALIDADO' not in r['answer']
def test_literal_for_partial_unknown():
 r=doc_engine().answer('Pregunta histórica',call=answer_fixture([good()],['Falta información sobre efectos.'],[dict(id='c1',supported=True)]),plan=plan(doc()))
 assert r['status']=='partial' and MISSING+'.' in r['answer'] and 'Falta información sobre efectos' in r['answer']
def test_excel_records_partial_and_abstention(tmp_path):
 from openpyxl import load_workbook
 e=Engine()
 rq=task('t1','quant',dict(op='query',family='growth',geos=['CHL'],periods=['2001']))
 rm=task('t2','missing',dict(reason='No hay evidencia'))
 a=e.answer('Pregunta mixta',plan=plan(rq,rm))
 b=e.answer('Pregunta no respondible',plan=plan(rm))
 p=export_five(SimpleNamespace(state={'answers':[a,b]}),tmp_path/'respuestas.xlsx')
 ws=load_workbook(p).active
 assert ws.max_row==6 and ws.cell(2,4).value=='partial' and MISSING+'.' in ws.cell(2,3).value
 assert 'https://' in ws.cell(2,5).value and MISSING+'.' in ws.cell(3,3).value
 assert ws.cell(4,2).value in ('',None)
