import os, subprocess, sys, tempfile, time, urllib.request, urllib.error, json, socket
from pathlib import Path
ORIGIN='https://aledeniiz.github.io'
def test_pages_backend():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'; host=f'127.0.0.1:{port}'
    with tempfile.TemporaryDirectory() as d:
        env=dict(os.environ,PORT=str(port),ECONMEMORY_BACKEND_HOST=host,ECONMEMORY_USER='demo',ECONMEMORY_PASSWORD='local-test-password',ECONMEMORY_BUDGET='0',ECONMEMORY_SESSION=str(Path(d)/'state.json'),ECONMEMORY_MAX_QUERIES='1')
        p=subprocess.Popen([sys.executable,str(Path(__file__).resolve().parents[1]/'pages_backend.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def req(path, data=None, token=None, origin=ORIGIN, method=None):
            h={'Origin':origin,'Content-Type':'application/json'}
            if token:h['Authorization']='Bearer '+token
            try:r=urllib.request.urlopen(urllib.request.Request(url+path, data=None if data is None else json.dumps(data).encode(),headers=h,method=method),timeout=30)
            except urllib.error.HTTPError as e:r=e
            with r:return r.code,dict(r.headers),r.read()
        try:
            for i in range(60):
                try:
                    if req('/healthz')[0]==200:break
                except (OSError,urllib.error.URLError):time.sleep(.2)
            else:raise AssertionError('No inicia')
            assert req('/api/state')[0]==401
            assert req('/api/state',origin='https://other.invalid')[0]==403
            assert req('/api/login',data={'username':'demo','password':'local-test-password'},origin='https://other.invalid')[0]==403
            code,h,_=req('/api/ask',method='OPTIONS');assert code==204 and h['Access-Control-Allow-Origin']==ORIGIN
            code,h,b=req('/api/login',data={'username':'demo','password':'local-test-password'});assert code==200 and 'Set-Cookie' not in h
            t=json.loads(b)['token'];assert req('/api/state',token=t)[0]==200
            assert req('/api/ask',data={'question':'¿Qué diferencias hubo entre las crisis de 1929 y 2008 y cómo afectaron al desempleo?'},token=t)[0]==200
            assert req('/api/ask',data={'question':'otra pregunta'},token=t)[0]==429
            assert req('/api/export',token=t)[0]==200
            assert req('/api/logout',data={},token=t)[0]==200 and req('/api/state',token=t)[0]==401
        finally:p.terminate();p.wait(timeout=10)
