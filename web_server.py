"""Loopback-only EconMemory. Browser never sees API credentials or raw prompts."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import argparse,os,json,getpass,tempfile,re,types
from econmemory.session import Session
from export import export_five
ROOT=Path(__file__).resolve().parent
FILES={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8')}
def public_answer(r):
 return dict(question=r['question'],answer=r.get('answer',''),status=r.get('status'),latency_seconds=r.get('latency_seconds'),conversation=r.get('conversation','principal'),created_at=r.get('created_at'),repairs=r.get('plan_repairs',[]),components=[dict(kind=c.get('kind'),id=c.get('id'),question=c.get('question'),status=c.get('status'),unit=c.get('unit'),rows=c.get('rows',[]),expression=c.get('expression'),unknown=c.get('unknown',[]),verification=c.get('verification'),claims=c.get('claims',[]),citations=[{k:x.get(k) for k in ('ref','title','url','page','original_path','provenance_status','text','event_start','event_end','published_at')} for x in c.get('citations',[])],inputs=[{k:x.get(k) for k in ('geo','period','value','metadata')} for x in c.get('inputs',[])]) for c in r.get('components',[])])
class Handler(BaseHTTPRequestHandler):
 def send(self,b,typ,code=200,extra=None):
  self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'");self.send_header('X-Frame-Options','DENY')
  for k,v in (extra or {}).items():self.send_header(k,v)
  self.end_headers();self.wfile.write(b)
 def js(self,obj,code=200):self.send(json.dumps(obj,ensure_ascii=False).encode(),'application/json; charset=utf-8',code)
 def allowed(self):
  port=self.server.server_port;return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}') and self.headers.get('Origin') in (None,f'http://127.0.0.1:{port}',f'http://localhost:{port}')
 def do_GET(self):
  if not self.allowed():return self.js({'error':'Origen no autorizado'},403)
  p=urlparse(self.path);s=self.server.session
  if p.path=='/api/state':return self.js(dict(version='C20',model=s.state['model'],live=bool(s.key and s.budget),budget=s.budget,estimated_cost_usd=s.state['estimated_cost_usd'],history=[public_answer(r) for r in s.state['answers']]))
  if p.path=='/api/export':
   conv=parse_qs(p.query).get('conversation',['principal'])[0]
   answers=[x for x in s.state['answers'] if x.get('conversation','principal')==conv]
   with tempfile.TemporaryDirectory() as d:
    name=Path(d)/'EconMemory_5_respuestas.xlsx';export_five(types.SimpleNamespace(state={'answers':answers}),name);return self.send(name.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',extra={'Content-Disposition':'attachment; filename=EconMemory_5_respuestas.xlsx'})
  if p.path in FILES:
   file,typ=FILES[p.path];return self.send((ROOT/'web'/file).read_bytes(),typ)
  return self.js({'error':'No encontrado'},404)
 def do_POST(self):
  if not self.allowed() or self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.js({'error':'Origen o tipo no autorizado'},403)
  if self.path!='/api/ask':return self.js({'error':'No encontrado'},404)
  try:
   n=int(self.headers.get('Content-Length','0'));assert 0<n<=20000;d=json.loads(self.rfile.read(n));q=d['question'];conv=d.get('conversation','principal');assert isinstance(q,str) and 0<len(q.strip())<=4000 and isinstance(conv,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',conv)
  except Exception:return self.js({'error':'Pregunta inválida'},400)
  try:
   from datetime import datetime,timezone
   s=self.server.session;r=s.ask(q.strip());r['conversation']=conv;r['created_at']=datetime.now(timezone.utc).isoformat();s.save();return self.js(dict(result=public_answer(r),cost=s.state['estimated_cost_usd']))
  except Exception:return self.js({'error':'No se pudo completar la consulta. Revisa el registro del servidor.'},500)
def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--budget',type=float,default=0);p.add_argument('--session',default='results/c20/web_session.json');a=p.parse_args();key=(os.getenv('OPENAI_API_KEY') or getpass.getpass('Clave OpenAI (oculta): ')) if a.budget else None
 s=HTTPServer(('127.0.0.1',a.port),Handler);s.session=Session(a.session,key,a.budget);print(f'EconMemory C20 http://127.0.0.1:{a.port} | Luna habilitado: {bool(key)}',flush=True);s.serve_forever()
if __name__=='__main__':main()
