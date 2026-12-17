"""Generate public catalog metadata from a local EconMemory snapshot, never text or observation values."""
from pathlib import Path
import argparse, csv, json, sqlite3, collections
ROOT=Path(__file__).resolve().parents[1]
def write_csv(path,columns,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f);writer.writerow(columns);writer.writerows(rows)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=ROOT/'.econmemory-local')
    parser.add_argument('--output',type=Path,default=ROOT/'data/catalog')
    args=parser.parse_args();d=args.snapshot/'data';o=args.output;o.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect((d/'economics.sqlite').resolve().as_uri()+'?mode=ro',uri=True) as db:
        series,geos,families=db.execute('SELECT count(*), count(DISTINCT geo), count(DISTINCT family) FROM series').fetchone()
        obs=db.execute('SELECT count(*) FROM obs').fetchone()[0]
        rows=db.execute('''SELECT s.dataset,s.family,s.unit,s.frequency,COUNT(DISTINCT s.id),COUNT(DISTINCT s.geo),COUNT(o.period),MIN(o.period),MAX(o.period) FROM series s LEFT JOIN obs o ON s.id=o.series GROUP BY s.dataset,s.family,s.unit,s.frequency ORDER BY s.dataset,s.family,s.unit,s.frequency''')
        write_csv(o/'indicadores.csv',['dataset','familia','unidad','frecuencia','series','territorios','observaciones','primer_periodo','ultimo_periodo'],rows)
        rows=db.execute('SELECT geo,geo_name,count(*),count(DISTINCT family) FROM series GROUP BY geo,geo_name ORDER BY geo')
        write_csv(o/'territorios.csv',['codigo','nombre','series','familias'],rows)
    docs={};provenance=collections.Counter()
    with (d/'chunks.jsonl').open(encoding='utf-8') as f:
        for line in f:
            x=json.loads(line);p=x.get('provenance_status','');provenance[p]+=1
            q=docs.setdefault(x['source'],[x['title'],x['url'],set(),0,set()])
            q[2].add(x.get('language') or '');q[3]+=1;q[4].add(p)
    write_csv(o/'documentos.csv',['id_fuente','titulo','url','idiomas','fragmentos','procedencia'],[(k,v[0],v[1],'|'.join(sorted(v[2])),v[3],'|'.join(sorted(v[4]))) for k,v in sorted(docs.items())])
    (o/'resumen.json').write_text(json.dumps({'version':'C20-UAX','series':series,'observaciones':obs,'territorios_y_agregados':geos,'familias':families,'fuentes_documentales':len(docs),'fragmentos':sum(provenance.values()),'procedencia_fragmentos':dict(provenance)},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
