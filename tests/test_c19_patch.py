import json
from econmemory.targeted import recover_missing,contrast,retryable
from econmemory.engine import parse_json
from econmemory.quant import Quant
from econmemory.retrieval import Retriever

def t(question,reason,candidate=None):
    spec={'reason':reason}
    if candidate is not None:spec['candidate']=candidate
    return {'id':'t1','kind':'missing','question':question,'depends_on':[],'spec':spec}
def p(t,amb=()):return {'tasks':[t],'ambiguities':list(amb)}
def leaf(f,g,y):return {'op':'query','family':f,'geos':[g],'periods':[str(y)],'dataset':'WDI'}
def test_probe_unseen_verified():
    q=Quant();a=p(t('¿Cuál fue la inflación de Chile en 2010?','El catálogo no acredita cobertura',leaf('inflation','CHL',2010)))
    z,c=recover_missing(a,a['tasks'][0]['question'],q,lambda *x: (_ for _ in ()).throw(AssertionError('no extra calls')),'',parse_json)
    assert z['tasks'][0]['kind']=='quant' and c[0]['kind']=='coverage_probe_verified'
def test_absent_data_stays_missing():
    a=p(t('¿Cuál fue la inflación de Chile en 1901?','El catálogo no ofrece la serie',leaf('inflation','CHL',1901)));z,c=recover_missing(a,'',Quant(),lambda *args:'','',parse_json)
    assert z['tasks'][0]['kind']=='missing' and c[0]['kind']=='coverage_probe_rejected'
def test_material_ambiguity_stays_missing():
    a=p(t('¿Cuál fue el PIB de Canadá en 1925?','El catálogo no acredita cobertura'),['No consta moneda ni nominal/real'])
    z,c=recover_missing(a,'',Quant(),lambda *args: (_ for _ in ()).throw(AssertionError()),'',parse_json);assert not c and z['tasks'][0]['kind']=='missing'
def test_retry_once_unseen():
    a=p(t('¿Qué cociente entre exportaciones e importaciones de Chile en 2010?','No consta el orden del cociente'),['orden del cociente'])
    q=Quant();ast={'op':'ratio','left':leaf('exports_usd','CHL',2010),'right':leaf('imports_usd','CHL',2010)}
    # Actual family IDs discovered in the existing catalog.
    for k,i in [('left','NE.EXP.GNFS.CD'),('right','NE.IMP.GNFS.CD')]:ast[k]['family']=q.db.execute('select family from series where indicator=? limit 1',(i,)).fetchone()[0]
    seen=[]
    def call(*args):seen.append(args[0]);return json.dumps({'spec':ast})
    z,c=recover_missing(a,'',q,call,'CAT',parse_json);assert seen==['coverage_retry'] and z['tasks'][0]['kind']=='quant'
def test_compare_no_new_claims():
    a=[{'kind':'doc','id':'t1','claims':[{'id':'c1','text':'Mecanismo A.','evidence':[{'ref':'E001'}]}]},{'kind':'doc','id':'t2','claims':[{'id':'c1','text':'Mecanismo B.','evidence':[{'ref':'E009'}]}]}]
    out,ids=contrast(a,'Contrasta las dos crisis',lambda *args:'{"pairs":[{"left":"t1:c1","right":"t2:c1"},{"left":"falso","right":"t2:c1"}]}',parse_json)
    assert ids==[['t1:c1','t2:c1']] and 'Mecanismo A. [t1:E001]' in out and 'Mecanismo B. [t2:E009]' in out and 'falso' not in out
def test_same_side_rejected():
    a=[{'kind':'doc','id':t,'claims':[{'id':'c1','text':'X','evidence':[{'ref':'E001'}]}]} for t in ('t1','t2')]
    assert contrast(a,'Compara los episodios',lambda *args:'{"pairs":[{"left":"t1:c1","right":"t1:c1"}]}',parse_json)==('',[])
def test_source_second_look_keeps_budget_and_time():
    r=Retriever();needs=[{'query':'United States banking liquidity responses during the Panic of 1907 emergency lending clearinghouse loan certificates Treasury actions policy','years':[1907]}]
    r.supplement=False;base=r.packet(needs);r.supplement=True;plus=r.packet(needs)
    assert plus['evidence'][:len(base['evidence'])]==base['evidence']
    assert plus['used_bytes']<=29000
    assert all(r.compatible(x,[1907]) for x in plus['evidence'])
    assert any('formed a panel to facilitate the issuance of clearing-house loan certificates' in x['text'] for x in plus['evidence'])
