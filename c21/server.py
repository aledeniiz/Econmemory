"""One-click isolated C21 server. C20 remains untouched, including its conversations."""
import argparse, getpass, json, os, threading, time, types, uuid, webbrowser
from pathlib import Path
from http.server import HTTPServer
from urllib.parse import urlparse,parse_qs
from tempfile import TemporaryDirectory
from econmemory.session import Session
from web_server import Handler as BaseHandler, public_answer, FILES
from export import export_five
from .c20_ui import direct,ranged,enrich
from .core import Engine21,finalize
from .localizacion_es import public_es,excel_es,prompt_es

ROOT=Path.cwd()
WEB=Path(__file__).resolve().parent/'web'

class Session21(Session):
    def __init__(self,path,key=None,budget_usd=0):
        super().__init__(path,key,budget_usd,engine=Engine21())
        self.state['ui_version']='C21';self.save()
    def call(self,kind,prompt,out):
        return super().call(kind,prompt_es(kind,prompt),out)
    def ask(self,question):
        start=time.perf_counter()
        # Existing exact local routes remain intact; only an explicit leaf may return partial coverage.
        r=direct(types.SimpleNamespace(quant=self.engine.strict),question) or ranged(self.engine,question)
        if r is not None:
            r=finalize(r);self.state['answers'].append(r)
        else:
            r=super().ask(question)
        enrich(r)
        r['latency_seconds']=time.perf_counter()-start;r['ui_version']='C21'
        self.save();return r

def presentation(r):
    view=public_es(public_answer(r))
    view['comparisons']=r.get('comparisons',[])
    return view

class Handler21(BaseHandler):
    def do_GET(self):
        if not self.allowed():return self.js({'error':'Origen no autorizado'},403)
        p=urlparse(self.path);s=self.server.session
        if p.path in FILES:
            name,typ=FILES[p.path];return self.send((WEB/name).read_bytes(),typ)
        if p.path=='/api/state':
            return self.js({'version':'C21','model':s.state['model'],'live':bool(s.key and s.budget),'budget':s.budget,'estimated_cost_usd':s.state['estimated_cost_usd'],'history':[presentation(r) for r in s.state['answers']]})
        if p.path=='/api/export':
            conv=parse_qs(p.query).get('conversation',['principal'])[0]
            rs=[excel_es(r) for r in s.state['answers'] if r.get('conversation','principal')==conv]
            with TemporaryDirectory() as d:
                f=Path(d)/'EconMemory_C21_5_respuestas.xlsx';export_five(types.SimpleNamespace(state={'answers':rs}),f)
                return self.send(f.read_bytes(),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',extra={'Content-Disposition':'attachment; filename=EconMemory_C21_5_respuestas.xlsx'})
        return self.js({'error':'No encontrado'},404)
    def js(self,obj,code=200):
        if code==200 and isinstance(obj,dict) and 'result' in obj:
            # BaseHandler already records the answer; use that full result for the localized presentation.
            r=self.server.session.state['answers'][-1]
            obj=dict(obj,result=presentation(r))
        return super().js(obj,code)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--offline',action='store_true');parser.add_argument('--no-browser',action='store_true');parser.add_argument('--port',type=int,default=8766)
    args=parser.parse_args()
    with HTTPServer(('127.0.0.1',args.port),Handler21) as server:
        key=None
        if not args.offline:
            try:
                import tkinter as tk
                from tkinter.simpledialog import askstring
                root=tk.Tk();root.withdraw();key=askstring('EconMemory C21 · versión experimental','Clave OpenAI (opcional).\nSin clave: consultas locales de indicadores.',show='*',parent=root);root.destroy()
            except Exception:key=getpass.getpass('Clave API opcional: ')
        key=(key or '').strip()
        path=ROOT/'local_history'/'c21.json'
        if path.exists():
            old=json.loads(path.read_text(encoding='utf-8'))
            if any(x['status']!='completed' for x in old['calls']):
                path.rename(path.with_name('c21_bloqueada_'+uuid.uuid4().hex+'.json'))
                print('Sesión C21 bloqueada archivada; no se repiten llamadas.')
        server.session=Session21(path,key,0.50 if key else 0)
        url=f'http://127.0.0.1:{server.server_port}'
        print('EconMemory C21 experimental · '+url+' · C20 no modificado. Cierra esta ventana para detener C21.',flush=True)
        if not args.no_browser:threading.Timer(.4,lambda:webbrowser.open(url)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
