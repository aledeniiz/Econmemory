"""Small regression/contract tests using the real local snapshot; no API or synthetic chat responses."""
import hashlib,io,json,tempfile,threading,urllib.request
from pathlib import Path
from openpyxl import load_workbook
from econmemory.quant import Quant,Insufficient
from .coverage import CoverageQuant
from .core import Engine21,enhance_plan
from .server import Session21,Handler21,HTTPServer

def task(spec,q='Consulta de prueba'):
    return {'tasks':[{'id':'t1','kind':'quant','question':q,'depends_on':[],'spec':spec}],'ambiguities':[]}
def leaf(f,g,start,end):
    return {'op':'query','family':f,'geos':g,'start':str(start),'end':str(end),'frequency':'A','dataset':'WDI'}
def check():
    q=CoverageQuant();strict=Quant()
    # Full coverage must return precisely the same rows and metadata as C20.
    for f,gs,a,b in [('growth',['CAN','AUS'],2001,2009),('population',['NOR'],1990,2000),('unemployment',['FRA','DEU'],2012,2022),('nominal_gdp',['ESP'],2020,2023)]:
        n=leaf(f,gs,a,b)
        assert q.run(n)==strict.run(n)
    # Real gap: coverage is partial, not fabricated; all input periods must exist.
    n=leaf('inflation',['ARG'],2015,2023);r=q.run(n)
    assert r['status']=='partial' and r['coverage']['observed']==6 and r['missing_periods']['ARG']==['2015','2016','2017']
    assert all(x['metadata']['dataset']=='WDI' for x in r['inputs'])
    # No partial aggregate: 2015–2023 maximum, mean, compound and ranking all refuse.
    for op in ('max','min','mean','compound','rank'):
        try:q.run({'op':op,'input':n})
        except Insufficient:pass
        else:raise AssertionError(op+' incorrectly used incomplete data')
    for bad in [dict(n,unknown_field='x'),dict(n,geos=['NOT_A_COUNTRY']),dict(n,periods=['2035'],frequency='A'),dict(n,dataset='UNKNOWN')]:
        try:q.run(bad)
        except Insufficient:pass
        else:raise AssertionError('Invalid or unavailable query accepted')
    # A distinct real gap: WDI population before 1960; exact available years only.
    n2=leaf('population',['ESP'],1958,1962);r2=q.run(n2)
    assert r2['status']=='partial' and r2['missing_periods']['ESP']==['1958','1959']
    # Compound question: both AST requests retained, result contains actual series + maximum.
    n3=leaf('unemployment',['PRT'],2005,2014)
    wording='¿Cómo evolucionó el desempleo de Portugal entre 2005 y 2014 y en qué año alcanzó su máximo?'
    plan,changes=enhance_plan(task({'op':'max','input':n3},wording),wording)
    assert {t['spec']['op'] for t in plan['tasks']}=={'query','max'}
    e=Engine21()
    r3=e.answer(wording,plan=plan)
    assert {len(c['rows']) for c in r3['components']}=={1,10}
    # Broad historical planner input is transformed into retrieval; no generated claim asserted.
    p={'tasks':[{'id':'t1','kind':'missing','question':'¿Cómo afectó la Gran Depresión a la economía internacional?','depends_on':[],'spec':{'reason':'Alcance demasiado amplio; no especifica dimensiones'}}],'ambiguities':[]}
    rescued,_=enhance_plan(p,p['tasks'][0]['question'])
    assert rescued['tasks'][0]['kind']=='doc'
    p['tasks'][0]['question']='¿Cuánto habría crecido la economía sin la Gran Depresión?'
    assert enhance_plan(p,p['tasks'][0]['question'])[0]['tasks'][0]['kind']=='missing'
    # Actual corpus retrieval, not a simulated answer.
    packet=e.retriever.packet([{'query':'Bretton Woods collapse end dollar gold convertibility','variants':['fin convertibilidad dólar oro Bretton Woods'],'years':[1971]}])
    assert any('bretton woods' in x['text'].lower() and ('convertibility' in x['text'].lower() or 'gold' in x['text'].lower()) for x in packet['evidence'])
    assert all(e.retriever.compatible(x,[1971]) for x in packet['evidence'])
    assert len({x['ref'] for x in packet['evidence']})==len(packet['evidence'])
    # Real HTTP, new history, combined graph metadata, Excel and Spanish display.
    with tempfile.TemporaryDirectory() as d:
        with HTTPServer(('127.0.0.1',0),Handler21) as server:
            ready=threading.Event()
            def serve():
                server.session=Session21(Path(d)/'c21.json');ready.set();server.serve_forever()
            t=threading.Thread(target=serve,daemon=True);t.start();assert ready.wait(30)
            url='http://127.0.0.1:'+str(server.server_port)
            def ask(question):
                req=urllib.request.Request(url+'/api/ask',json.dumps({'question':question,'conversation':'principal'}).encode(),{'Content-Type':'application/json'})
                return json.load(urllib.request.urlopen(req))['result']
            try:
                a=ask('Compara el desempleo de Francia y Alemania entre 2012 y 2022')
                assert a['status']=='supported' and len(a['comparisons'])==1 and len(a['comparisons'][0]['periods'])==11
                assert 'puntos porcentuales' in a['answer_es'] and 'media' in a['answer_es']
                b=ask('¿Cómo evolucionó la inflación de Argentina entre 2015 y 2023?')
                assert b['status']=='partial' and '6/9' in b['answer_es'] and 'no se han interpolado' in b['answer_es'].lower()
                hist=json.load(urllib.request.urlopen(url+'/api/state'))
                assert hist['version']=='C21' and len(hist['history'])==2 and len(hist['history'][0]['comparisons'])==1
                assert 'comparisonChart' in urllib.request.urlopen(url+'/app.js').read().decode()
                xlsx=load_workbook(io.BytesIO(urllib.request.urlopen(url+'/api/export?conversation=principal').read())).active
                assert '6/9' in xlsx['C3'].value and 'https://' in xlsx['E3'].value
                assert not server.session.state['calls']
            finally:server.shutdown();t.join()
    manifest=json.loads(Path('FREEZE.json').read_text())['files']
    for n,h in manifest.items():
        with open(n,'rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,n
    print('Contratos C21: OK. 403 archivos C20 congelados intactos; ninguna llamada a la API.')
if __name__=='__main__':check()
