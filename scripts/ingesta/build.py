"""Reproducible normalization from originals. Network-free."""
from pathlib import Path
import sqlite3,json,csv,hashlib,gzip,re,math,ast,unicodedata,shutil
import pandas as pd
from bs4 import BeautifulSoup
from pypdf import PdfReader
R=Path(__file__).resolve().parent
SCHEMA='''create table series(id text primary key,geo text,geo_name text,family text,indicator text,unit text,frequency text,base_year integer,dataset text,source_url text,raw_path text,method text,status text);create table obs(series text,period text,value real,primary key(series,period));create index sx on series(family,geo,frequency);'''
EVENTS={'panic-of-1907':(1907,1908),'great-depression':(1929,1941),'stock-market-crash-of-1929':(1929,1929),'banking-panics-1930-31':(1930,1931),'banking-panics-1931-33':(1931,1933),'gold-reserve-act':(1933,1934),'recession-of-1937-38':(1937,1938),'bretton-woods-created':(1944,1973),'employment-act-of-1946':(1946,1946),'treasury-fed-accord':(1945,1951),'great-inflation':(1965,1982),'oil-shock-of-1973-74':(1973,1974),'oil-shock-of-1978-79':(1978,1979),'latin-american-debt-crisis':(1970,1989),'savings-and-loan-crisis':(1980,1995),'stock-market-crash-of-1987':(1987,1987),'asian-financial-crisis':(1997,1998),'great-moderation':(1982,2007),'subprime-mortgage-crisis':(2007,2010),'great-recession-of-200709':(2007,2009),'great-recession-and-its-aftermath':(2007,2015),'financial-crisis-2008':(2007,2011),'international-monetary-history':(1900,2004),'germany-hyperinflation':(1914,1923),'japan-bubble':(1980,2000),'china-reform':(1978,2020)}
def main():
 p=R/'data/economics.sqlite'
 if p.exists():p.unlink()
 c=sqlite3.connect(p);c.executescript(SCHEMA)
 def add(s,rows):
  vals=[]
  for period,v in rows:
   try:
    if v is not None and math.isfinite(float(v)) and 1900<=int(str(period)[:4])<=2026:vals.append((s['id'],str(period),float(v)))
   except (ValueError,TypeError):continue
  if vals:c.execute('insert or ignore into series values('+','.join('?'*13)+')',[s[k] for k in ['id','geo','geo_name','family','indicator','unit','frequency','base_year','dataset','source_url','raw_path','method','status']]);c.executemany('insert or replace into obs values(?,?,?)',vals)
 def series(j,g,name,fam,indicator,unit,freq='A',base=None,ds=None,method='',status='published'):
  ds=ds or j['kind'].upper();return dict(id=':'.join([ds,g,indicator,freq]),geo=g,geo_name=name,family=fam,indicator=indicator,unit=unit,frequency=freq,base_year=base,dataset=ds,source_url=j['url'],raw_path=j['path'],method=method,status=status)
 sources=json.loads((R/'data/sources.json').read_text());countries=[];names={};iso2={'EL':'GRC','UK':'GBR'};errors=[];chunks=[];derived=[]
 country=next((x for x in sources if x['kind']=='countries' and x['status']=='downloaded'),None)
 if country:
  countries=json.loads((R/country['path']).read_text())[1]
  for x in countries:names[x['id']]=x['name'];iso2[x['iso2Code']]=x['id']
 (R/'data/geographies.json').write_text(json.dumps(names,ensure_ascii=False));(R/'data/countries.json').write_text(json.dumps({x['id']:dict(name=x['name'],aggregate=x['region']['id']=='NA') for x in countries},ensure_ascii=False))
 oldchunks=[json.loads(l) for l in (R/'baseline/baseline/C10_1/data/chunks.jsonl').open()];needed={x.get('original_sha256') for x in oldchunks};found={}
 for root in [Path('/workspace/scratch/2d912a9113c8'),Path('/workspace/scratch/293ab3f138bf')]:
  for suffix in ('*.pdf','*.txt'):
   for path in root.rglob(suffix):
    if path.stat().st_size>50000000:continue
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    if h in needed and h not in found:
     dst=R/'data/raw'/('legacy_'+h+path.suffix);shutil.copyfile(path,dst);found[h]=str(dst.relative_to(R))
 (R/'data/legacy_originals.json').write_text(json.dumps(found,indent=2))
 for x in oldchunks:
  x.update(provenance_status='legacy original not bundled',event_years=sorted(set(map(int,re.findall(r'\b(?:19|20)\d{2}\b',x['text'])))),event_start=None,event_end=None,published_at=None)
  if x.get('original_sha256') in found:x['original_path']=found[x['original_sha256']];x['provenance_status']='original bundled, exact legacy hash'
  chunks.append(x)
 for j in sources:
  if j['status']!='downloaded':continue
  try:
   path=R/j['path'];kind=j['kind']
   if kind=='wdi':
    x=json.loads(path.read_text());assert len(x)==2 and x[0]['pages']==1,'Pagination incomplete';groups={}
    for r in x[1]:
     if r['value'] is not None:groups.setdefault((r['countryiso3code'] or r['country']['id'],r['country']['value']),[]).append((r['date'],r['value']))
    for (g,n),rows in groups.items():add(series(j,g,n,j['family'],j['code'],j['unit'],base=j['base_year'],ds='WDI',method='Original full-precision API; vintage '+str(x[0].get('lastupdated'))+'; definitions in wdi_metadata.json'),rows)
   elif kind=='fred':
    rows=[]
    for r in csv.DictReader(path.open()):
     try:v=float(r[j['code']])
     except ValueError:continue
     period=r['observation_date'];f=j['frequency']
     if f=='A':period=period[:4]
     if f=='M':period=period[:7]
     if f=='Q':period=period[:4]+'-Q'+str((int(period[5:7])-1)//3+1)
     rows.append((period,v))
    g='OIL_BRENT' if j['family']=='brent' else 'OIL_WTI' if j['family']=='wti' else 'USA';add(series(j,g,names.get(g,g),j['family'],j['code'],j['unit'],j['frequency'],ds='FRED',method='Native frequency/seasonal adjustment preserved; no implicit annual aggregation'),rows)
   elif kind=='xlsx':
    df=pd.read_excel(path,sheet_name='Full data')
    for (g,n),grp in df.groupby(['countrycode','country']):
     for col,fam,unit in [('gdppc','historical_gdppc','2011 international $/person'),('pop','population','persons')]:
      add(series(j,g,n,fam,col,unit,base=2011 if col=='gdppc' else None,ds='MPD2020',method='Maddison 2020 historical estimates; population thousands converted to persons'),[(str(int(r.year)),getattr(r,col)*(1000 if col=='pop' else 1)) for r in grp.itertuples()])
    rg=pd.read_excel(path,sheet_name='Regional data',header=None)
    for col in range(1,len(rg.columns)):
     n=str(rg.iloc[1,col]);g='MPD_'+re.sub('[^A-Z0-9]+','_',n.upper()).strip('_');fam='historical_gdppc' if col<=8 or col==18 else 'population';rows=[]
     for _,r in rg.iloc[3:].iterrows():
      try:rows.append((str(int(r.iloc[0])),float(r.iloc[col])*(1000 if fam=='population' else 1)))
      except (ValueError,TypeError):pass
     add(series(j,g,n,fam,fam,'2011 international $/person' if fam=='historical_gdppc' else 'persons',base=2011 if fam=='historical_gdppc' else None,ds='MPD2020_REGIONS',method='Published regional aggregate, definitions in original workbook Notes; population thousands converted to persons'),rows)
   elif kind=='imf':
    obj=json.loads(path.read_text());code=next(iter(obj['values']))
    for g,vals in obj['values'][code].items():add(series(j,g,names.get(g,g),j['family'],code,'% GDP' if j['family']=='debt' else '% annual',ds='IMF',method='DataMapper vintage; per-country observed/estimate/forecast cutoff unavailable. Requires explicit allow_estimates.',status='estimate_status_unknown'),vals.items())
   elif kind=='eurostat':
    x=json.loads(path.read_text());dims=x['id'];size=x['size'];inv={d:{v:k for k,v in x['dimension'][d]['category']['index'].items()} for d in dims};groups={}
    for key,v in x.get('value',{}).items():
     k=int(key);coords={}
     for d,z in reversed(list(zip(dims,size))):coords[d]=inv[d][k%z];k//=z
     g0=coords['geo'];g=iso2.get(g0,g0);groups.setdefault((g,g0),[]).append((coords['time'],v))
    for (g,g0),rows in groups.items():
     fam='hicp_inflation' if j['family']=='inflation' else j['family'];unit='% GDP general government EDP' if fam=='debt' else '% labor force age15-74' if fam=='unemployment' else '% annual HICP';method='Fixed dimensions '+json.dumps({d:list(x['dimension'][d]['category']['index']) for d in dims if d not in ('geo','time')});add(series(j,g,names.get(g,g0),fam,j['name'],unit,ds='EUROSTAT',method=method),rows)
   elif kind=='un':
    groups={}
    with gzip.open(path,'rt',encoding='utf-8-sig') as f:
     for r in csv.DictReader(f):
      y=int(r['Time'])
      if not 1950<=y<=2023:continue
      g=r['ISO3_code'] or 'UN_'+r['LocID'];n=r['Location']
      for col,fam,mult,u in [('TPopulation1July','population',1000,'persons'),('LEx','life',1,'years'),('TFR','fertility',1,'births per woman')]:
       if r[col] not in ('','...'):groups.setdefault((g,n,col,fam,u),[]).append((str(y),float(r[col])*mult))
    for (g,n,col,fam,u),rows in groups.items():add(series(j,g,n,fam,col,u,ds='UN_WPP2024',method='WPP2024 estimates only 1950-2023; all projections excluded; population converted from thousands'),rows)
   elif kind=='oecd':
    df=pd.read_csv(path);cols=['REF_AREA','MEASURE','UNIT_MEASURE','ADJUSTMENT','FREQ','ACTIVITY','TRANSFORMATION','TIME_HORIZ','METHODOLOGY','UNIT_MULT','BASE_PER']
    for keys,grp in df.groupby(cols,dropna=False):
     d=dict(zip(cols,keys));g=d['REF_AREA'];freq=d['FREQ']
     if freq!='M':continue
     sid=':'.join(str(d[k]) for k in cols[1:]);mult=int(d['UNIT_MULT']) if pd.notna(d['UNIT_MULT']) else 0;u=str(d['UNIT_MEASURE'])+' '+str(d['ADJUSTMENT'])+' transform='+str(d['TRANSFORMATION'])+' methodology='+str(d['METHODOLOGY'])+' base='+str(d['BASE_PER']);add(series(j,g,names.get(g,g),'leading_indicator',sid,u,freq,ds='OECD',method='All identity dimensions retained; original unit multiplier applied; status flags in original CSV'),zip(grp.TIME_PERIOD,grp.OBS_VALUE*(10**mult)))
   elif kind in ('html','pdf'):
    if kind=='html':
     soup=BeautifulSoup(path.read_text(),'html.parser');title=soup.title.get_text(' ',strip=True) if soup.title else j['name']
     if 'Content Not Found' in title:raise ValueError('Soft 404')
     main=soup.select_one('main') or soup.select_one('article') or soup
     for t in main.select('nav,script,style,footer,header'):t.decompose()
     pages=[(None,main.get_text('\n',strip=True))];published=next((x.get('content') for x in soup.select('meta[property="article:published_time"],meta[name="date"]')),None)
    else:title=j['name'];published=None;pages=[(i+1,p.extract_text()) for i,p in enumerate(PdfReader(path).pages)]
    a,b=EVENTS.get(j.get('event_topic'),(None,None))
    for page,text in pages:
     paras=[p.strip() for p in text.split('\n') if len(p.strip())>30];plain='\n'.join(paras)
     # Store the TXT intermediate actually used for chunking, alongside originals.
     txt=R/'data/text'/f"{j['name']}_{page}.txt";txt.parent.mkdir(exist_ok=True);txt.write_text(plain);derived.append(dict(source=j['name'],original=j['path'],txt=str(txt.relative_to(R)),sha256=hashlib.sha256(plain.encode()).hexdigest()))
     buf='';offset=0
     for para in paras+['']:
      if len(buf)+len(para)>1800 or not para:
       if len(buf)>100:
        h=hashlib.sha256((j['name']+str(page)+str(offset)+buf).encode()).hexdigest();chunks.append(dict(id='C17-'+h[:24],parent_id=j['name']+':'+str(page)+':'+str(offset),source=j['name'],title=title,url=j['url'],page=page,heading=j.get('event_topic',''),text=buf,language='en',original_path=j['path'],original_sha256=j['sha256'],txt_path=str(txt.relative_to(R)),event_start=a,event_end=b,event_years=sorted(set(map(int,re.findall(r'\b(?:19|20)\d{2}\b',buf)))),published_at=published,provenance_status='original bundled'));offset+=1
       buf=para
      else:buf+='\n'+para
  except Exception as e:errors.append(dict(name=j['name'],error=type(e).__name__+': '+str(e)));print('INGEST ERROR',errors[-1],flush=True)
 # Preserve baseline as lower-priority explicitly labelled snapshots.
 tree=ast.parse((R/'baseline/C16/catalog.py').read_text());fam={}
 for n in tree.body:
  if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='FAMILIES':fam=ast.literal_eval(n.value)
 def norm(t):return ''.join(ch for ch in unicodedata.normalize('NFKD',str(t).lower()) if not unicodedata.combining(ch))
 imap={norm(i):f for f,(inds,als) in fam.items() for i in inds};oldpath=R/'baseline/C13/work/econmemory_030/data/warehouse/economics.sqlite';old=sqlite3.connect(oldpath.as_uri()+'?mode=ro',uri=True);old.row_factory=sqlite3.Row;groups={}
 for r in old.execute('select * from observations'):
  r=dict(r);key=tuple(r[k] for k in ('series_id','geo_id','geo_name','dataset','indicator','unit','frequency','base_year','source_url','method','local_path'));groups.setdefault(key,[]).append((r['period'],r['value']))
 for key,rows in groups.items():
  sid,g,n,ds,ind,u,freq,base,url,method,path=key;s=dict(id='LEGACY:'+sid+':'+freq,geo=g,geo_name=n,family=imap.get(norm(ind),'exact:'+norm(ind)),indicator=ind,unit=u,frequency=freq,base_year=base,dataset=ds,source_url=url,raw_path=str(oldpath.relative_to(R)),method='C16 snapshot; original path '+str(path)+'; '+str(method),status='legacy_snapshot_not_revalidated');add(s,rows)
 c.commit()
 with (R/'data/chunks.jsonl').open('w') as f:
  for x in chunks:f.write(json.dumps(x,ensure_ascii=False)+'\n')
 (R/'data/txt_manifest.json').write_text(json.dumps(derived,indent=2))
 with (R/'data/coverage.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['series','geo','name','family','dataset','unit','frequency','base_year','min_period','max_period','n','periods_present'])
  for s in c.execute('select id,geo,geo_name,family,dataset,unit,frequency,base_year from series'):
   ps=[x[0] for x in c.execute('select period from obs where series=? order by period',(s[0],))];w.writerow([*s,min(ps),max(ps),len(ps),'|'.join(ps)])
 c.execute('vacuum');summary=dict(series=c.execute('select count(*) from series').fetchone()[0],observations=c.execute('select count(*) from obs').fetchone()[0],geo_ids=c.execute('select count(distinct geo) from series').fetchone()[0],families=c.execute('select count(distinct family) from series').fetchone()[0],chunks=len(chunks),new_chunks=sum(x['id'].startswith('C17') for x in chunks),document_sources=len({x['source'] for x in chunks}),new_document_sources=len({x['source'] for x in chunks if x['id'].startswith('C17')}),legacy_originals_recovered=len(found),ingest_errors=errors)
 (R/'results/build.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()
