"""Build-time acquisition only. Never imported during a query."""
from pathlib import Path
import requests,json,hashlib,time,concurrent.futures,datetime
R=Path(__file__).resolve().parent;RAW=R/'data/raw';RAW.mkdir(parents=True,exist_ok=True)
WDI={
'NY.GDP.MKTP.CD':('nominal_gdp','USD current',None),'NY.GDP.MKTP.KD':('real_gdp','USD constant 2015',2015),'NY.GDP.PCAP.CD':('nominal_gdppc','USD current/person',None),'NY.GDP.PCAP.KD':('real_gdppc','USD constant 2015/person',2015),'NY.GDP.MKTP.KD.ZG':('growth','% annual',None),'FP.CPI.TOTL.ZG':('inflation','% annual',None),'FP.CPI.TOTL':('cpi','index 2010=100',2010),'SL.UEM.TOTL.ZS':('unemployment','% labor force modeled ILO',None),'GC.DOD.TOTL.GD.ZS':('central_debt','% GDP central government',None),'NE.TRD.GNFS.ZS':('trade','% GDP',None),'NE.EXP.GNFS.CD':('exports_value','USD current',None),'NE.IMP.GNFS.CD':('imports_value','USD current',None),'NE.EXP.GNFS.ZS':('exports','% GDP',None),'NE.IMP.GNFS.ZS':('imports','% GDP',None),'FR.INR.RINR':('real_interest','% real lending rate',None),'FR.INR.LEND':('lending_interest','% annual',None),'PA.NUS.FCRF':('exchange','LCU per USD period average',None),'SP.POP.TOTL':('population','persons',None),'SL.GDP.PCAP.EM.KD':('productivity','constant 2021 international $ per employed',2021),'NY.GDP.PCAP.PP.KD':('ppp_gdppc','constant 2021 international $/person',2021),'NE.GDI.TOTL.ZS':('investment','% GDP',None),'NV.IND.MANF.ZS':('manufacturing','% GDP',None),'NV.AGR.TOTL.ZS':('agriculture','% GDP',None),'BN.CAB.XOKA.GD.ZS':('current_account','% GDP',None),'SP.DYN.LE00.IN':('life','years',None),'SP.DYN.TFRT.IN':('fertility','births per woman',None)}
FRED={'UNRATE':('unemployment','% labor force','M'),'CPIAUCSL':('cpi','index 1982-1984=100 SA','M'),'FEDFUNDS':('policy_rate','%','M'),'DGS10':('bond_yield','%','D'),'DEXUSEU':('exchange','USD per EUR','D'),'DCOILBRENTEU':('brent','USD/barrel','D'),'DCOILWTICO':('wti','USD/barrel','D'),'GDP':('nominal_gdp','billion USD SAAR','Q'),'GDPC1':('real_gdp','billion chained 2017 USD SAAR','Q'),'GFDEGDQ188S':('federal_debt','% GDP','Q'),'INDPRO':('industrial_production','index 2017=100 SA','M'),'M2SL':('money','billion USD SA','M'),'GS10':('bond_yield','%','M'),'A191RL1A225NBEA':('growth','% annual','A')}
def job(name,url,kind,**m):return dict(name=name,url=url,kind=kind,**m)
def jobs():
 a=[job('wdi_'+k,'https://api.worldbank.org/v2/country/all/indicator/'+k+'?source=2&format=json&per_page=20000&date=1960:2026','wdi',code=k,family=v[0],unit=v[1],base_year=v[2]) for k,v in WDI.items()]
 a += [job('wdi_countries','https://api.worldbank.org/v2/country?format=json&per_page=500','countries'),job('wdi_metadata','https://api.worldbank.org/v2/indicator?format=json&per_page=30000','metadata')]
 a += [job('fred_'+k,'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k,'fred',code=k,family=v[0],unit=v[1],frequency=v[2]) for k,v in FRED.items()]
 a += [job('maddison2020','https://www.rug.nl/ggdc/historicaldevelopment/maddison/data/mpd2020.xlsx','xlsx'),job('maddison2023','https://dataverse.nl/api/access/datafile/421303','xlsx')]
 for n,query in {'debt':'gov_10dd_edpt1?lang=en&freq=A&sector=S13&na_item=GD&unit=PC_GDP','unemployment':'une_rt_a?lang=en&freq=A&age=Y15-74&sex=T&unit=PC_ACT','inflation':'prc_hicp_aind?lang=en&freq=A&coicop=CP00&unit=RCH_A_AVG'}.items():a.append(job('eurostat_'+n,'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'+query,'eurostat',family=n))
 for n,code in [('debt','GGXWDG_NGDP'),('growth','NGDP_RPCH'),('inflation','PCPIPCH')]:a.append(job('imf_'+n,'https://www.imf.org/external/datamapper/api/v1/'+code,'imf',family=n))
 a += [job('un_population','https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz','un'),job('oecd_cli','https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI/.?startPeriod=1990-01&format=csvfile','oecd')]
 for slug in ['panic-of-1907','great-depression','stock-market-crash-of-1929','banking-panics-1930-31','banking-panics-1931-33','gold-reserve-act','recession-of-1937-38','bretton-woods-created','employment-act-of-1946','treasury-fed-accord','great-inflation','oil-shock-of-1973-74','oil-shock-of-1978-79','latin-american-debt-crisis','savings-and-loan-crisis','stock-market-crash-of-1987','asian-financial-crisis','great-moderation','subprime-mortgage-crisis','great-recession-of-200709','great-recession-and-its-aftermath','federal-reserve-history']:
  a.append(job('fedhistory_'+slug,'https://www.federalreservehistory.org/essays/'+slug,'html',event_topic=slug))
 for n,u,k,t in [
 ('ecb_crisis2008','https://www.ecb.europa.eu/press/key/date/2011/html/sp110606_1.en.html','html','financial-crisis-2008'),('ecb_response2008','https://www.ecb.europa.eu/press/key/date/2011/html/sp110412.es.html','html','financial-crisis-2008'),('imf_history','https://www.imf.org/external/pubs/ft/fandd/2004/09/pdf/boughton.pdf','pdf','international-monetary-history'),('bundesbank_hyperinflation','https://www.bundesbank.de/en/tasks/topics/inflation-lessons-learnt-from-history-666006','html','germany-hyperinflation'),('boj_bubble','https://www2.boj.or.jp/archive/en/announcements/press/koen_2000/ko0005a.htm','html','japan-bubble'),('imf_japan','https://www.imf.org/external/pubs/nft/2003/japan/index.htm','html','japan-bubble'),('imf_asia','https://www.imf.org/external/pubs/ft/op/opfinsec/op188.pdf','pdf','asian-financial-crisis'),('wb_china','https://thedocs.worldbank.org/en/doc/bdadc16a4f5c1c88a839c0f905cde802-0070012022/original/Poverty-Synthesis-Report-final.pdf','pdf','china-reform'),('imf_asia_lessons','https://www.imf.org/external/pubs/ft/fandd/1999/09/pdf/lane.pdf','pdf','asian-financial-crisis')]:a.append(job(n,u,k,event_topic=t))
 return a
def fetch(j):
 ext={'xlsx':'.xlsx','html':'.html','pdf':'.pdf','fred':'.csv','un':'.csv.gz','oecd':'.csv'}.get(j['kind'],'.json');p=RAW/(j['name']+ext);r=dict(j)
 if p.exists():b=p.read_bytes();return dict(r,status='downloaded',path=str(p.relative_to(R)),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),downloaded_at=datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.timezone.utc).isoformat(),timestamp_basis='original mtime')
 attempts=[]
 for attempt in range(3 if j['kind']=='wdi' else 1):
  u=j['url']+('&recovery='+str(attempt) if attempt else '')
  try:
   x=requests.get(u,timeout=(10,60));x.raise_for_status();b=x.content
   if j['kind'] in ('wdi','countries','metadata','imf','eurostat'):json.loads(b)
   if j['kind']=='xlsx' and not b.startswith(b'PK'):raise ValueError('Not XLSX; returned HTML/protection instead')
   if j['kind']=='fred' and not b.startswith(b'observation_date,'):raise ValueError('Not FRED CSV')
   if j['kind']=='html' and b'Content Not Found' in b:raise ValueError('Soft 404 excluded')
   p.write_bytes(b);r.update(status='downloaded',path=str(p.relative_to(R)),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),downloaded_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),resolved_url=x.url,last_modified=x.headers.get('Last-Modified'));break
  except Exception as e:attempts.append(dict(url=u,error=type(e).__name__+': '+str(e)[:150]));r.update(status='failed',attempts=attempts)
 print(j['name'],r['status'],r.get('bytes'),flush=True);return r
if __name__=='__main__':
 out=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e:
  for x in e.map(fetch,jobs()):
   out.append(x);p=R/'data/sources.tmp';p.write_text(json.dumps(out,ensure_ascii=False,indent=2));p.replace(R/'data/sources.json')
 print('Finished',len(out))
