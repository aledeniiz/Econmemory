"""Integration check; no API spend. Real retrieval in no-key mode."""
import subprocess,sys,time,json,tempfile,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).parent
with tempfile.TemporaryDirectory() as d:
 port=8767;p=subprocess.Popen([sys.executable,str(ROOT/'web_server.py'),'--port',str(port),'--session',str(Path(d)/'session.json')],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  url=f'http://127.0.0.1:{port}'
  for i in range(120):
   try:
    with urllib.request.urlopen(url+'/api/state',timeout=1) as r:assert json.load(r)['version']=='C20';break
   except Exception:time.sleep(.25)
  else:raise RuntimeError('server not ready')
  # HTTP integration is portable without Chromium. Browser visual test requires a working executable.
  with urllib.request.urlopen(url) as r:assert b'EconMemory' in r.read()
  for f in ('app.js','style.css'):
   with urllib.request.urlopen(url+'/'+f) as r:assert len(r.read())>1000
  req=urllib.request.Request(url+'/api/ask',data=json.dumps({'question':'¿Qué ocurrió con el crecimiento de España en 2009?','conversation':'principal'}).encode(),headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=60) as r:
   answer=json.load(r)['result'];assert answer['status']=='pending_semantic_plan' and answer['conversation']=='principal'
  with urllib.request.urlopen(url+'/api/state') as r:
   history=json.load(r)['history'];assert len(history)==1 and history[0]['conversation']=='principal'
  req=urllib.request.Request(url+'/api/ask',data=b'{"question":"test"}',headers={'Content-Type':'application/json','Origin':'https://example.com'})
  try:urllib.request.urlopen(req);raise AssertionError('foreign origin accepted')
  except urllib.error.HTTPError as ex:assert ex.code==403
  with urllib.request.urlopen(url+'/api/export?conversation=principal') as r:assert r.read(2)==b'PK'
  print('PASS: real local backend, no-API response, conversation persistence, static assets, foreign origin rejection, Excel response; 0 API calls')
 finally:p.terminate();p.wait(timeout=10)
