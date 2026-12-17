"""Explicit offline import of PDF/TXT/CSV/Excel/SQLite; run before a new freeze."""
from pathlib import Path
import json,sqlite3,hashlib,shutil,datetime,argparse,math
from econmemory.quant import ROOT

def ingest(file,kind,source_url,dataset='USER',method='User-supplied; verify methodology'):
 p=Path(file).resolve();b=p.read_bytes();h=hashlib.sha256(b).hexdigest();target=ROOT/'data/raw'/('import_'+h+p.suffix.lower());shutil.copyfile(p,target);receipt=dict(original=str(target.relative_to(ROOT)),sha256=h,url=source_url,method=method,imported_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
 if kind=='document':
  if p.suffix.lower()=='.pdf':
   from pypdf import PdfReader
   pages=[(i+1,x.extract_text()) for i,x in enumerate(PdfReader(p).pages)]
  elif p.suffix.lower()=='.txt':pages=[(None,b.decode('utf-8-sig'))]
  else:raise ValueError('Documentos: PDF o TXT')
  chunks=[]
  for page,body in pages:
   for pos in range(0,len(body),1400):
    text=body[pos:pos+1800]
    if not text.strip():continue
    cid=hashlib.sha256((h+str(page)+str(pos)).encode()).hexdigest();chunks.append(dict(id='LOCAL-'+cid[:24],parent_id=cid,source=h,title=p.name,text=text,url=source_url,page=page,heading='',event_years=[],event_start=None,event_end=None,published_at=None,original_path=receipt['original'],original_sha256=h,provenance_status='user original bundled'))
  with (ROOT/'data/chunks.jsonl').open('a') as f:
   for x in chunks:f.write(json.dumps(x,ensure_ascii=False)+'\n')
  receipt['chunks']=len(chunks)
 else:
  import pandas as pd
  if p.suffix.lower()=='.csv':df=pd.read_csv(p,dtype={'period':str,'geo':str,'frequency':str})
  elif p.suffix.lower()=='.xlsx':df=pd.read_excel(p,dtype={'period':str,'geo':str,'frequency':str})
  elif p.suffix.lower() in ('.sqlite','.db'):
   db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);df=pd.read_sql_query('select * from observations',db);db.close()
  else:raise ValueError('Datos: CSV, XLSX o SQLite observations')
  cols=['geo','family','indicator','unit','frequency','period','value']
  if not set(cols)<=set(df) or df[cols].isna().any().any():raise ValueError('Se requieren dimensiones y valores explícitos: '+','.join(cols))
  if not set(df.frequency)<=set(['A','Q','M','D','5Y']):raise ValueError('Frecuencia inválida')
  records=[]
  for r in df.to_dict('records'):
   v=float(r['value']);base=r.get('base_year');base=None if pd.isna(base) else int(base)
   if not math.isfinite(v) or not 1900<=int(str(r['period'])[:4])<=2026:raise ValueError('Valor/periodo inválido')
   sid='IMPORT:'+h[:16]+':'+':'.join(str(r[k]) for k in cols[:5])+':'+str(base);records.append((sid,r,base,v))
  db=sqlite3.connect(ROOT/'data/economics.sqlite')
  try:
   with db:
    for sid,r,base,v in records:
     db.execute('insert or ignore into series values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(sid,r['geo'],r.get('geo_name',r['geo']),r['family'],r['indicator'],r['unit'],r['frequency'],base,dataset,source_url,receipt['original'],method,'user_imported'));db.execute('insert into obs values(?,?,?)',(sid,str(r['period']),v))
  finally:db.close()
  receipt['observations']=len(records)
 with (ROOT/'data/imports.jsonl').open('a') as f:f.write(json.dumps(receipt)+'\n')
 return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('file');p.add_argument('--kind',choices=['document','data'],required=True);p.add_argument('--url',required=True);p.add_argument('--dataset',default='USER');p.add_argument('--method',default='User-supplied');a=p.parse_args();print(ingest(a.file,a.kind,a.url,a.dataset,a.method))
