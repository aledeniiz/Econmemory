"""Export anonymised, reproducible evaluation metadata without questions, answer text or quotes."""
import argparse,csv,json,statistics,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS=['id','cohorte','categoria','puntos','puntos_C18','calificacion','estado_motor','llamadas','tokens_entrada','tokens_salida','coste_estimado_usd','latencia_s','afirmaciones','citas','citas_coincidentes','citas_original_hash_verificado','rechazos_internos','error_ejecucion']
def num(x,k):return float(x[k]) if x.get(k) else 0
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('csv_privado',type=Path);p.add_argument('--output',type=Path,default=ROOT/'evaluation');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    with a.csv_privado.open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f,delimiter=';'))
    if len(r)!=38 or {i['cohorte'] for i in r}!={'regresion','ineditas'}:raise ValueError('Se requiere la evaluación real C19 de 38 casos')
    with (a.output/'c19_casos.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore');w.writeheader();w.writerows(r)
    groups=collections.defaultdict(list)
    for x in r:groups[x['categoria']].append(x)
    with (a.output/'c19_categorias.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['categoria','n','utilidad_sobre_10','n_ineditas','utilidad_ineditas_sobre_10'])
        for k,g in sorted(groups.items()):
            fresh=[x for x in g if x['cohorte']=='ineditas']
            w.writerow([k,len(g),round(10*sum(num(x,'puntos') for x in g)/len(g),4),len(fresh),round(10*sum(num(x,'puntos') for x in fresh)/len(fresh),4) if fresh else ''])
    fresh=[x for x in r if x['cohorte']=='ineditas'];reg=[x for x in r if x['cohorte']=='regresion']
    stats={'version_evaluada':'C19','n':len(r),'n_ineditas':len(fresh),'n_regresion':len(reg),'utilidad_total_sobre_10':10*statistics.mean(num(x,'puntos') for x in r),'utilidad_ineditas_sobre_10':10*statistics.mean(num(x,'puntos') for x in fresh),'utilidad_regresion_sobre_10':10*statistics.mean(num(x,'puntos') for x in reg),'utilidad_c18_mismas_18_sobre_10':10*statistics.mean(num(x,'puntos_C18') for x in reg),'citas':sum(num(x,'citas') for x in r),'citas_literales_verificadas':sum(num(x,'citas_coincidentes') for x in r),'originales_hash_verificado':sum(num(x,'citas_original_hash_verificado') for x in r),'coste_estimado_usd':sum(num(x,'coste_estimado_usd') for x in r),'latencia_media_s':statistics.mean(num(x,'latencia_s') for x in r)}
    (a.output/'c19_metricas.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
