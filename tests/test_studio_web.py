"""Integration with real frozen local retrieval. No API credentials, no paid calls."""
from pathlib import Path
import tempfile,subprocess,sys,os,time,json,urllib.request,urllib.error,http.cookiejar,socket
from openpyxl import load_workbook
import io
ROOT=Path(__file__).resolve().parents[1]
def test_studio_contract():
    with tempfile.TemporaryDirectory() as td:
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        url=f'http://127.0.0.1:{port}';env=dict(os.environ,ECONMEMORY_USER='demo',ECONMEMORY_PASSWORD='local-test-only-password');env.pop('OPENAI_API_KEY',None)
        proc=subprocess.Popen([sys.executable,str(ROOT/'studio_server.py'),'--port',str(port),'--budget','0','--max-queries','1','--session',str(Path(td)/'session.json')],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        def req(path,data=None,origin=url,host=None):
            h={}
            if data is not None:h={'Content-Type':'application/json','Origin':origin}
            if host:h['Host']=host
            r=urllib.request.Request(url+path,data=None if data is None else json.dumps(data).encode(),headers=h)
            try:
                with opener.open(r,timeout=60) as res:return res.status,res.read(),res.headers
            except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
        try:
            for i in range(120):
                try:
                    if req('/')[0]==200:break
                except (OSError,urllib.error.URLError):pass
                time.sleep(.2)
            else:raise AssertionError('Servidor no listo')
            assert req('/api/state')[0]==401 and req('/api/export')[0]==401
            assert req('/api/ask',{'question':'q'})[0]==401
            assert req('/api/login',{'username':'demo','password':'local-test-only-password'},origin='https://evil.example')[0]==403
            assert req('/api/login',{'username':'demo','password':'incorrect'})[0]==401
            assert req('/',host='evil.example')[0]==403
            code,_,head=req('/api/login',{'username':'demo','password':'local-test-only-password'})
            assert code==200 and 'HttpOnly' in head['Set-Cookie'] and 'SameSite=Strict' in head['Set-Cookie']
            assert 'local-test-only-password' not in head['Set-Cookie']
            assert req('/api/state')[0]==200
            assert req('/app.js')[0]==200 and req('/style.css')[0]==200
            assert req('/api/ask',{'question':'¿Cómo evolucionó la inflación española en la crisis de 2008?','conversation':'defensa'},origin='https://evil.example')[0]==403
            status,raw,_=req('/api/ask',{'question':'¿Cómo evolucionó la inflación española en la crisis de 2008?','conversation':'defensa'})
            assert status==200,raw;data=json.loads(raw);assert data['result']['status']=='pending_semantic_plan'
            assert 'No dispongo de evidencia suficiente para responder' in data['result']['answer']
            assert data['attempts']==1 and data['cost']==0
            assert req('/api/ask',{'question':'Segunda consulta','conversation':'defensa'})[0]==429
            code,xlsx,headers=req('/api/export?conversation=defensa');assert code==200
            sheet=load_workbook(io.BytesIO(xlsx)).active;assert sheet.max_row==6 and 'inflación española' in sheet.cell(2,2).value
            assert req('/api/logout',{})[0]==200 and req('/api/state')[0]==401
            state=json.loads((Path(td)/'session.json').read_text());assert len(state['calls'])==0 and state['studio_attempts']==1
            assert 'local-test-only-password' not in json.dumps(state)
        finally:proc.terminate();proc.wait(timeout=10)
