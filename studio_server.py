"""EconMemory Studio: authenticated, same-origin presentation layer over frozen C20-UAX.
Local loopback only; optional temporary HTTPS ingress through cloudflared.
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from datetime import datetime, timezone
from collections import deque
import argparse, getpass, hashlib, hmac, json, os, re, secrets, shutil, subprocess, tempfile, threading, time, types, sys
from econmemory.session import Session
from export import export_five
from web_server import public_answer

ROOT=Path(__file__).resolve().parent
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),'/favicon.svg':('favicon.svg','image/svg+xml')}
COOKIE='econmemory_auth'
TTL=4*3600
TUNNEL_RE=re.compile(r'https://[a-z0-9-]+\.trycloudflare\.com\b')
class StudioHTTP(HTTPServer):
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(20);return sock,addr
class Studio:
    def __init__(self,session,username,password,max_queries):
        if not isinstance(username,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,48}',username):raise ValueError('Usuario: 1–48 letras, números, punto, guion o guion bajo')
        if not isinstance(password,str) or not 12<=len(password)<=256:raise ValueError('Contraseña: mínimo 12 caracteres, máximo 256')
        if not 1<=max_queries<=100:raise ValueError('Máximo de consultas: 1–100')
        self.session=session;self.username=username;self.max_queries=max_queries
        self.salt=secrets.token_bytes(32);self.digest=self.password_hash(password)
        self.tokens={};self.failures=deque();self.remote_host=None
        self.session.state.setdefault('studio_attempts',len(self.session.state['answers']));self.session.save()
    def password_hash(self,p):return hashlib.pbkdf2_hmac('sha256',p.encode('utf-8'),self.salt,300_000)
    def login(self,u,p):
        now=time.monotonic()
        while self.failures and now-self.failures[0]>300:self.failures.popleft()
        if len(self.failures)>=8:return None,'Demasiados intentos. Espera cinco minutos.'
        ok=hmac.compare_digest(str(u).encode(),self.username.encode()) and hmac.compare_digest(self.password_hash(p),self.digest)
        if not ok:self.failures.append(now);return None,'Usuario o contraseña incorrectos.'
        # One active browser session at a time; sign-in revokes older sessions.
        self.tokens.clear();token=secrets.token_urlsafe(32);self.tokens[token]=now+TTL
        return token,None
    def authenticated(self,t):
        expiry=self.tokens.get(t,0)
        if expiry<=time.monotonic():self.tokens.pop(t,None);return False
        return True
class Handler(BaseHTTPRequestHandler):
    server_version='EconMemoryStudio'
    sys_version=''
    def log_message(self,fmt,*args):pass
    @property
    def studio(self):return self.server.studio
    def expected_origin(self):
        host=self.headers.get('Host','')
        port=self.server.server_port
        if host in (f'127.0.0.1:{port}',f'localhost:{port}'):return 'http://'+host
        if self.studio.remote_host and host==self.studio.remote_host:return 'https://'+host
        return None
    def request_ok(self,post=False):
        origin=self.expected_origin()
        if not origin:return False
        incoming=self.headers.get('Origin')
        if post:return incoming==origin and self.headers.get('Content-Type','').split(';')[0]=='application/json'
        return incoming in (None,origin)
    def token(self):
        try:return SimpleCookie(self.headers.get('Cookie',''))[COOKIE].value
        except (KeyError,ValueError,CookieError):return ''
    def cookie(self,t='',clear=False):
        remote=(self.expected_origin() or '').startswith('https://')
        # Secure only for real HTTPS tunnel. Local loopback is HTTP.
        return f'{COOKIE}={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age={0 if clear else TTL}'+('; Secure' if remote else '')
    def send(self,b,typ,code=200,extra=None):
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store, private');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('X-Robots-Tag','noindex, nofollow')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
        if (self.expected_origin() or '').startswith('https://'):self.send_header('Strict-Transport-Security','max-age=3600')
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers();self.wfile.write(b)
    def js(self,obj,code=200,extra=None):self.send(json.dumps(obj,ensure_ascii=False).encode(),'application/json; charset=utf-8',code,extra)
    def body(self):
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=20000:raise ValueError('Tamaño inválido')
        d=json.loads(self.rfile.read(n))
        if not isinstance(d,dict):raise ValueError('Solicitud inválida')
        return d
    def auth(self):
        if self.studio.authenticated(self.token()):return True
        self.js({'error':'Inicia sesión para continuar.'},401);return False
    def do_GET(self):
        if not self.request_ok():return self.js({'error':'Origen no autorizado'},403)
        p=urlparse(self.path);s=self.studio.session
        if p.path in ASSETS:
            f,typ=ASSETS[p.path];return self.send((ROOT/'studio'/f).read_bytes(),typ)
        if not self.auth():return
        if p.path=='/api/state':
            return self.js(dict(version='C20-UAX',model=s.state['model'],live=bool(s.key and s.budget),budget=s.budget,estimated_cost_usd=s.state['estimated_cost_usd'],attempts=s.state['studio_attempts'],max_queries=self.studio.max_queries,history=[public_answer(r) for r in s.state['answers']]))
        if p.path=='/api/export':
            conv=parse_qs(p.query).get('conversation',['principal'])[0]
            if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',conv):return self.js({'error':'Conversación inválida'},400)
            answers=[x for x in s.state['answers'] if x.get('conversation','principal')==conv]
            with tempfile.TemporaryDirectory() as d:
                name=Path(d)/'EconMemory_5_respuestas.xlsx';export_five(types.SimpleNamespace(state={'answers':answers}),name)
                return self.send(name.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',extra={'Content-Disposition':'attachment; filename=EconMemory_5_respuestas.xlsx'})
        return self.js({'error':'No encontrado'},404)
    def do_POST(self):
        if not self.request_ok(post=True):return self.js({'error':'Origen o tipo no autorizado'},403)
        try:d=self.body()
        except (ValueError,TypeError,UnicodeError):return self.js({'error':'Solicitud inválida'},400)
        if self.path=='/api/login':
            u,p=d.get('username'),d.get('password')
            if not isinstance(u,str) or not isinstance(p,str) or len(u)>48 or len(p)>256:return self.js({'error':'Credenciales inválidas'},400)
            t,msg=self.studio.login(u,p)
            if not t:return self.js({'error':msg},429 if msg.startswith('Demasiados') else 401)
            return self.js({'ok':True},extra={'Set-Cookie':self.cookie(t)})
        if not self.auth():return
        if self.path=='/api/logout':
            self.studio.tokens.pop(self.token(),None);return self.js({'ok':True},extra={'Set-Cookie':self.cookie(clear=True)})
        if self.path!='/api/ask':return self.js({'error':'No encontrado'},404)
        q,conv=d.get('question'),d.get('conversation','principal')
        if not isinstance(q,str) or not 0<len(q.strip())<=4000 or not isinstance(conv,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',conv):return self.js({'error':'Pregunta inválida'},400)
        s=self.studio.session
        if s.state['studio_attempts']>=self.studio.max_queries:return self.js({'error':'Límite de consultas de la demostración alcanzado.'},429)
        s.state['studio_attempts']+=1;s.save()
        try:
            r=s.ask(q.strip());r['conversation']=conv;r['created_at']=datetime.now(timezone.utc).isoformat();s.save()
            return self.js(dict(result=public_answer(r),cost=s.state['estimated_cost_usd'],attempts=s.state['studio_attempts']))
        except Exception:
            return self.js({'error':'No se pudo completar la consulta. Revisa el registro del servidor; no se reintenta automáticamente.'},500)

def open_tunnel(server,cloudflared):
    # No account or domain, no publication of files. Exact generated host is allowlisted.
    proc=subprocess.Popen([cloudflared,'tunnel','--url',f'http://127.0.0.1:{server.server_port}','--no-autoupdate'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    ready=threading.Event(); info={'url':None,'registered':False}
    def read():
        for line in proc.stdout:
            m=TUNNEL_RE.search(line)
            if m:info['url']=m.group()
            if 'Registered tunnel connection' in line:info['registered']=True
            if info['url'] and info['registered'] and not ready.is_set():
                url=info['url'];server.studio.remote_host=urlparse(url).hostname
                print('URL HTTPS temporal:',url,flush=True);ready.set()
    threading.Thread(target=read,daemon=True).start()
    try:
        if not ready.wait(45):raise RuntimeError('No se pudo confirmar la conexión HTTPS. Comprueba cloudflared y la red.')
    except BaseException:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        raise
    return proc
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8766);p.add_argument('--budget',type=float,default=.10);p.add_argument('--max-queries',type=int,default=12);p.add_argument('--session',default='results/studio/session.json');p.add_argument('--online',action='store_true');p.add_argument('--cloudflared',default='cloudflared');a=p.parse_args()
    if not 0<=a.budget<=5:p.error('Presupuesto entre 0 y 5 USD estimados')
    cloud=shutil.which(a.cloudflared) if a.online else None
    if a.online and not cloud:p.error('Instala cloudflared (documentación oficial en docs/DESPLIEGUE_STUDIO.md) o ejecuta sin --online.')
    user=os.getenv('ECONMEMORY_USER') or input('Usuario de acceso [profesor]: ').strip() or 'profesor'
    password=os.getenv('ECONMEMORY_PASSWORD') or getpass.getpass('Contraseña privada (mínimo 12 caracteres): ')
    key=(os.getenv('OPENAI_API_KEY') or getpass.getpass('Clave OpenAI (entrada oculta): ')) if a.budget else None
    server=StudioHTTP(('127.0.0.1',a.port),Handler);server.studio=Studio(Session(a.session,key,a.budget),user,password,a.max_queries);del password,key
    print(f'EconMemory Studio · http://127.0.0.1:{server.server_port} · Luna habilitado: {bool(server.studio.session.key)}',flush=True)
    tunnel=None
    try:
        if a.online:
            try:tunnel=open_tunnel(server,cloud)
            except RuntimeError as err:print(str(err)+' Se mantiene únicamente el acceso local.',flush=True)
        print('Ctrl+C para detener el servidor y el enlace.',flush=True);server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.server_close()
        if tunnel and tunnel.poll() is None:
            tunnel.terminate()
            try:tunnel.wait(timeout=8)
            except subprocess.TimeoutExpired:tunnel.kill();tunnel.wait()
if __name__=='__main__':main()
