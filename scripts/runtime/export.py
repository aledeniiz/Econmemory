"""Export only real session answers to an auxiliary five-row Excel sheet."""
def export_five(session,path='EconMemory_5_respuestas.xlsx'):
 import pandas as pd
 rows=[]
 def safe(v):
  v=str(v);return "'"+v if v.startswith(('=','+','-','@','\t','\r')) else v
 for i,r in enumerate(session.state['answers'][-5:],1):
  refs=[]
  for c in r.get('components',[]):
   for e in c.get('citations',[]):refs.append(f"{c['id']}:{e['ref']} | {e['title']} | página {e.get('page')} | {e['url']} | {e.get('original_path')}")
   for e in c.get('inputs',[]):
    m=e.get('metadata',{});refs.append(f"{e.get('series')} | {e.get('geo')} | {e.get('period')} | {e.get('value')} | {m.get('unit')} | base {m.get('base_year')} | {m.get('source_url')}")
  rows.append(dict(N=i,Pregunta=safe(r['question']),Respuesta=safe(r.get('answer','')),Estado=r.get('status'),Referencias=safe('\n'.join(dict.fromkeys(refs))),Latencia_s=r.get('latency_seconds')))
 while len(rows)<5:rows.append(dict(N=len(rows)+1,Pregunta='',Respuesta='',Estado='',Referencias='',Latencia_s=''))
 pd.DataFrame(rows).to_excel(path,index=False);return path
