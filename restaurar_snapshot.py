"""Restauración local del snapshot exacto desde el ZIP académico C20 UAX.
No realiza descargas ni descomprime rutas ajenas al manifiesto.
"""
from pathlib import Path
import argparse, hashlib, json, zipfile, shutil, tempfile
ROOT=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivo',type=Path,help='EconMemory_C20_UAX_Entrega.zip')
    args=parser.parse_args()
    manifest=json.loads((ROOT/'FREEZE.json').read_text())['files']
    missing=[]
    with zipfile.ZipFile(args.archivo) as z, tempfile.TemporaryDirectory() as tmp:
        prefix='EconMemory_C20/'
        staged=[]
        for name,digest in manifest.items():
            dest=ROOT/name
            if not dest.resolve().is_relative_to(ROOT):raise SystemExit('Ruta no permitida')
            if dest.is_file():
                if sha(dest)!=digest:raise SystemExit('Archivo congelado modificado: '+name)
                continue
            if not name.startswith(('data/','baseline/')):raise SystemExit('Falta código del repositorio: '+name)
            with z.open(prefix+name) as f, (Path(tmp)/str(len(staged))).open('wb') as out:
                shutil.copyfileobj(f,out)
            stage=Path(tmp)/str(len(staged))
            if sha(stage)!=digest:raise SystemExit('SHA256 incorrecto: '+name)
            staged.append((stage,dest))
        for stage,dest in staged:
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(stage,dest)
    print('Snapshot verificado; archivos restaurados:',len(staged))
if __name__=='__main__':main()
