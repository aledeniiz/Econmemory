"""Desktop wrapper: C20-UAX engine and session untouched."""
import argparse, os, sys, webbrowser, threading, getpass, math
from pathlib import Path
from http.server import HTTPServer
from urllib.parse import urlparse
import web_server
from econmemory.session import Session

ROOT=Path(__file__).resolve().parent
class LocalHandler(web_server.Handler):
    def do_GET(self):
        if not self.allowed(): return self.js({'error':'Origen no autorizado'},403)
        if urlparse(self.path).path in web_server.FILES:
            name,typ=web_server.FILES[urlparse(self.path).path]
            return self.send((ROOT/'local_web'/name).read_bytes(),typ)
        return super().do_GET()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--session',default=str(ROOT/'local_history'/'session.json'))
    args=parser.parse_args()
    key=None; budget=0
    if not args.offline:
        print('EconMemory C20-UAX | gpt-6-luna')
        print('La clave no se guarda. Sin clave, solo se recuperan candidatos locales.')
        key=getpass.getpass('Clave API OpenAI (entrada oculta; Enter para modo sin API): ').strip()
        if key:
            while True:
                try:
                    budget=float(input('Limite acumulado estimado en USD [0.50]: ').strip().replace(',','.') or '0.50')
                    if math.isfinite(budget) and 0<budget<=5: break
                except ValueError: pass
                print('Introduce un importe mayor de 0 y hasta 5 USD.')
    with HTTPServer(('127.0.0.1',args.port),LocalHandler) as server:
        server.session=Session(args.session,key,budget)
        key=None
        url=f'http://127.0.0.1:{server.server_port}/'
        print('Abriendo '+url+' | Cierra esta ventana para detener EconMemory.')
        if not args.no_browser: threading.Timer(.3,lambda:webbrowser.open(url)).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
