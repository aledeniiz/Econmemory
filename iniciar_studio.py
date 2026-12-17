"""One-time Windows-friendly bootstrap. No paid infrastructure; secrets entered only in server terminal."""
from pathlib import Path
import hashlib, os, platform, shutil, subprocess, sys, urllib.request, venv
ROOT=Path(__file__).resolve().parent
VERSION='2026.12.1'
WINDOWS_SHA='a2d069c637a199e208a83fc38247ae7cccd128d90d2335ed74f31224cb83db3b'
def filehash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get_tunnel():
    installed=shutil.which('cloudflared')
    if installed:return installed
    if os.name!='nt' or platform.machine().lower() not in ('amd64','x86_64'):
        print('Instala cloudflared desde https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/');return None
    d=ROOT/'.studio-bin';d.mkdir(exist_ok=True);target=d/'cloudflared.exe'
    if target.exists() and filehash(target)==WINDOWS_SHA:return str(target)
    print('Se descargará el ejecutable oficial cloudflared '+VERSION+' de GitHub (gratuito, sin cuenta).')
    if input('¿Descargar y verificar su SHA-256? [S/n]: ').strip().lower() not in ('','s','si','sí'):return None
    part=target.with_suffix('.tmp')
    try:
        url=f'https://github.com/cloudflare/cloudflared/releases/download/{VERSION}/cloudflared-windows-amd64.exe'
        with urllib.request.urlopen(url,timeout=60) as response,part.open('wb') as dest:shutil.copyfileobj(response,dest)
        if filehash(part)!=WINDOWS_SHA:raise ValueError('SHA-256 inesperado')
        part.replace(target);return str(target)
    except Exception as e:
        part.unlink(missing_ok=True);print('No se descargó cloudflared:',type(e).__name__);return None
def main():
    if sys.version_info[:2] not in ((3,11),(3,12)):raise SystemExit('Utiliza Python 3.11 o 3.12.')
    os.chdir(ROOT)
    if not (ROOT/'data/economics.sqlite').is_file() or not (ROOT/'data/chunks.jsonl').is_file():raise SystemExit('Falta el snapshot. Extrae el paquete completo o ejecuta restaurar_snapshot.py con el ZIP de entrega.')
    print('EconMemory Studio · C20-UAX · infraestructura 0 €')
    env=ROOT/'.venv';python=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not python.is_file():venv.EnvBuilder(with_pip=True).create(env)
    stamp=env/'econmemory_requirements.sha256';digest=filehash(ROOT/'requirements.txt')
    if not stamp.is_file() or stamp.read_text()!=digest:
        subprocess.check_call([str(python),'-m','pip','install','-r',str(ROOT/'requirements.txt')])
        stamp.write_text(digest)
    online=input('Modo [1] HTTPS temporal desde internet, [2] solo local: ').strip()=='1'
    options=[]
    if online:
        tunnel=get_tunnel()
        if tunnel:options=['--online','--cloudflared',tunnel]
        else:print('Continúa en modo local: http://127.0.0.1:8766')
    limit=input('Máximo de preguntas [12]: ').strip() or '12'
    budget=input('Presupuesto estimado USD [0.10; 0 = sin API]: ').strip() or '0.10'
    # Existing checkpoint retains the query count and model expenditure.
    subprocess.call([str(python),str(ROOT/'studio_server.py'),'--budget',budget,'--max-queries',limit,*options])
if __name__=='__main__':main()
