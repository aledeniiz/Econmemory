"""Build-time-only additions; originals preserved; no acquisition during queries."""
from pathlib import Path
import json,hashlib,datetime,re,requests
from bs4 import BeautifulSoup
R=Path(__file__).resolve().parent
S=[('c18_ecb_energy_terms','https://www.ecb.europa.eu/press/economic-bulletin/focus/2022/html/ecb.ebbox202203_01~a3fe116ba1.en.html','energy imports and terms of trade',(2021,2022),'2022'),('c18_ecb_energy_distribution','https://www.ecb.europa.eu/press/economic-bulletin/focus/2023/html/ecb.ebbox202302_05~d811cd64f4.en.html','energy shock distribution',(2021,2022),'2023'),('c18_cbi_irish_crisis','https://www.centralbank.ie/news/article/address-by-deputy-governor-stefan-gerlach-to-zinsforum-frankfurt','Irish banking crisis guarantees recapitalisation',(2007,2011),'2011'),('c18_imf_capital_flows','https://www.elibrary.imf.org/abstract/book/9781513539942/ch08.xml','capital account opening capital flows',None,'2016')]
def digest(b):return hashlib.sha256(b).hexdigest()
manifest=json.loads((R/'data/sources.json').read_text());txt_manifest=json.loads((R/'data/txt_manifest.json').read_text());existing={x['name'] for x in manifest};log=[]
for name,url,topic,episode,published in S:
 if name in existing:continue
 try:
  resp=requests.get(url,timeout=22);resp.raise_for_status();body=resp.content;soup=BeautifulSoup(body,'html.parser');title=soup.title.get_text(' ',strip=True)
  main=soup.select_one('main') or soup.select_one('article') or soup
  for t in main.select('nav,script,style,footer,header'):t.decompose()
  paras=[x.get_text(' ',strip=True) for x in main.select('p,h2,h3,li')];paras=[p for p in paras if len(p)>65];plain='\n'.join(dict.fromkeys(paras));
  if len(plain)<2000 or any(x in title.lower() for x in ('access denied','not found','just a moment','captcha')):raise ValueError('Bad or inadequate original')
  # Verify the body actually contains the subject, not a generic error page.
  required={'c18_ecb_energy_terms':['terms of trade','gas'],'c18_ecb_energy_distribution':['energy','aggregate income'],'c18_cbi_irish_crisis':['guarantee','september 2008'],'c18_imf_capital_flows':['liberalization','sudden stops']}[name]
  if not all(x in plain.lower() for x in required):raise ValueError('Subject absent from extracted content')
  raw=R/'data/raw'/f'{name}.html';txt=R/'data/text'/f'{name}.txt';raw.write_bytes(body);txt.write_text(plain);h=digest(body);a,b=episode or (None,None);chunks=[];buf=''
  # Word-boundary split for long paragraphs, then pack with limited overlap between paragraphs.
  import textwrap
  segments=[part for par in dict.fromkeys(paras) for part in textwrap.wrap(par,1400,break_long_words=False,break_on_hyphens=False)]
  for seg in segments+['']:
   if len(buf)+len(seg)>1850 or not seg:
    if len(buf)>100:
     offset=len(chunks);cid='C18-'+digest((name+str(offset)+buf).encode())[:24];chunks.append(dict(id=cid,parent_id=name+':'+str(offset),source=name,title=title,url=url,page=None,heading=topic,text=buf,language='en',original_path=str(raw.relative_to(R)),original_sha256=h,txt_path=str(txt.relative_to(R)),event_start=a,event_end=b,event_years=sorted(set(map(int,re.findall(r'\b(?:19|20)\d{2}\b',buf)))),published_at=published,provenance_status='original bundled'))
    buf=seg
   else:buf=(buf+'\n'+seg).strip()
  # General capital flows source is conceptual: do not infer episode from source publication.
  if episode is None:
   for c in chunks:c['event_years']=[]
  if not chunks:raise ValueError('No chunks')
  with (R/'data/chunks.jsonl').open('a') as f:
   for c in chunks:f.write(json.dumps(c,ensure_ascii=False)+'\n')
  manifest.append(dict(name=name,url=url,path=str(raw.relative_to(R)),status='downloaded',kind='html',sha256=h,bytes=len(body),downloaded_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),event_topic=topic,publication_year=published,event_period=episode));txt_manifest.append(dict(source=name,original=str(raw.relative_to(R)),txt=str(txt.relative_to(R)),sha256=digest(plain.encode())));log.append(dict(name=name,status='downloaded',chunks=len(chunks),sha256=h))
 except Exception as e:log.append(dict(name=name,status='failed',error=type(e).__name__+': '+str(e)))
 (R/'data/sources.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));(R/'data/txt_manifest.json').write_text(json.dumps(txt_manifest,indent=2));(R/'results/c18/source_additions.json').write_text(json.dumps(log,indent=2));print(log[-1],flush=True)
