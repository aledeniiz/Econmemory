"""Cloud entry point: the C20-UAX engine stays frozen. Exact-origin bearer auth."""
import os, math
from urllib.parse import urlparse
from studio_server import StudioHTTP, Studio, Handler, Session
ORIGIN = 'https://aledeniiz.github.io'
class PagesHandler(Handler):
    def expected_origin(self):
        host = os.environ.get('RENDER_EXTERNAL_HOSTNAME') or os.environ.get('ECONMEMORY_BACKEND_HOST')
        return 'https://' + host if host and self.headers.get('Host') == host else None
    def request_ok(self, post=False):
        return bool(self.expected_origin() and self.headers.get('Origin') == ORIGIN and
                    (not post or self.headers.get('Content-Type','').split(';')[0] == 'application/json'))
    def token(self):
        value = self.headers.get('Authorization','')
        return value[7:] if value.startswith('Bearer ') and len(value) < 256 else ''
    def send(self,b,typ,code=200,extra=None):
        headers=dict(extra or {})
        headers.pop('Set-Cookie',None)
        if self.request_ok():
            headers.update({'Access-Control-Allow-Origin':ORIGIN,'Vary':'Origin'})
        return super().send(b,typ,code,headers)
    def do_OPTIONS(self):
        if not self.request_ok() or urlparse(self.path).path not in ('/api/state','/api/login','/api/logout','/api/ask','/api/export'):
            return self.js({'error':'Origen no autorizado'},403)
        self.send(b'','text/plain',204,{'Access-Control-Allow-Methods':'GET, POST, OPTIONS',
              'Access-Control-Allow-Headers':'Authorization, Content-Type','Access-Control-Max-Age':'600'})
    def do_GET(self):
        if self.path=='/healthz':
            return self.js({'status':'ok'})
        if not self.path.startswith('/api/'):
            return self.js({'error':'No encontrado'},404)
        return super().do_GET()
    def do_POST(self):
        if self.path=='/api/login':
            if not self.request_ok(post=True):
                return self.js({'error':'Origen no autorizado'},403)
            try:d=self.body()
            except (ValueError,TypeError,UnicodeError):return self.js({'error':'Solicitud inválida'},400)
            u,p=d.get('username'),d.get('password')
            if not isinstance(u,str) or not isinstance(p,str) or len(u)>48 or len(p)>256:
                return self.js({'error':'Credenciales inválidas'},400)
            t,msg=self.studio.login(u,p)
            if not t:return self.js({'error':msg},429 if msg.startswith('Demasiados') else 401)
            return self.js({'ok':True,'token':t})
        return super().do_POST()
def main():
    key=os.environ.get('OPENAI_API_KEY')
    budget=float(os.environ.get('ECONMEMORY_BUDGET','0'))
    if not math.isfinite(budget) or not 0<=budget<=5:raise ValueError('Presupuesto inválido')
    if budget and not key:raise ValueError('Configure OPENAI_API_KEY')
    host=os.environ.get('RENDER_EXTERNAL_HOSTNAME') or os.environ.get('ECONMEMORY_BACKEND_HOST')
    if not host:raise ValueError('Configure hostname del backend')
    user=os.environ['ECONMEMORY_USER'];password=os.environ['ECONMEMORY_PASSWORD']
    server=StudioHTTP(('0.0.0.0',int(os.getenv('PORT','10000'))),PagesHandler)
    server.studio=Studio(Session(os.getenv('ECONMEMORY_SESSION','results/studio/hosted.json'),key,budget),user,password,int(os.getenv('ECONMEMORY_MAX_QUERIES','12')))
    print('EconMemory C20-UAX listo',flush=True)
    try:server.serve_forever()
    finally:server.server_close()
if __name__=='__main__':main()
