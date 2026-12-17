"""Read-only dynamic series catalogue and semantic aliases. All values come from SQLite."""
import sqlite3,re,unicodedata,json
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass,asdict
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'C13/work/econmemory_030/data/warehouse/economics.sqlite'
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c))
def span_matches(n,alias):
 return [(m.start(),m.end()) for m in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',n)]
# Semantic mapping uses exact stored indicator definitions, not sample questions.
FAMILIES={
 'growth':(['REAL_GDP_GROWTH','Crecimiento del PIB real'],['crecimiento del pib real','crecimiento del pib','crecimiento economico','crecimiento economico real','tasa de crecimiento del pib','variacion anual del pib real','tasa de crecimiento del pib real']),
 'real_gdp':(['PIB real (índice de volumen)','REAL_GDP_LEVEL','PIB real'],['pib real','producto interior bruto real','producto interno bruto real','indice de pib real','indice del pib real']),
 'nominal_gdp':(['PIB nominal'],['pib nominal','producto interior bruto nominal','producto interno bruto nominal']),
 'real_gdppc':(['PIB real por habitante','PIB real por habitante (índice de volumen)'],['pib real por habitante','pib real per capita','pib per capita real','producto interior bruto real por habitante','pib real por persona','indice del pib real por habitante']),
 'nominal_gdppc':(['PIB nominal por habitante'],['pib nominal por habitante','pib nominal per capita']),
 'ppp_gdppc':(['PIB por habitante PPA'],['pib por habitante ppa','pib per capita ppa','pib por habitante en paridad de poder adquisitivo']),
 'unemployment':(['UNEMPLOYMENT_15PLUS','Desempleo'],['desempleo','paro','tasa de desempleo','tasa de paro','desempleo total','tasa de desempleo total']),
 'unemp_ind':(['Desempleo industrial (histórico)'],['desempleo industrial','paro industrial','desempleo industrial historico']),
 'inflation':(['CPI_INFLATION','Inflación IPC','Inflación histórica IPC'],['inflacion','inflacion ipc','inflacion anual','tasa de inflacion','inflacion historica','variacion anual del ipc']),
 'debt':(['GENERAL_GOVERNMENT_GROSS_DEBT_EDP'],['deuda publica','deuda bruta de las administraciones publicas','deuda publica bruta','deuda publica sobre el pib','ratio de deuda publica']),
 'trade':(['TRADE_GOODS_SERVICES_GDP_SHARE'],['apertura comercial','comercio exterior como porcentaje del pib','comercio de bienes y servicios','comercio total','peso del comercio','comercio exterior','apertura exterior']),
 'exports':(['EXPORTS_GOODS_SERVICES_GDP_SHARE'],['exportaciones de bienes y servicios','exportaciones sobre el pib','peso de las exportaciones','exportaciones como porcentaje del pib','exportaciones']),
 'imports':(['IMPORTS_GOODS_SERVICES_GDP_SHARE'],['importaciones de bienes y servicios','importaciones sobre el pib','peso de las importaciones','importaciones como porcentaje del pib','importaciones']),
 'balance':([],['saldo comercial','balanza comercial','saldo de bienes y servicios']),
 'energy':(['ENERGY_IMPORT_DEPENDENCY_TOTAL'],['dependencia energetica','dependencia de las importaciones energeticas','dependencia exterior de energia']),
 'rd':(['GROSS_DOMESTIC_EXPENDITURE_RD'],['gasto en i+d','inversion en i+d','gasto en investigacion y desarrollo','esfuerzo en i+d']),
 'population':(['Población'],['poblacion']),
 'fertility':(['Tasa de fecundidad total'],['tasa de fecundidad total','fecundidad','hijos por mujer']),
 'life':(['Esperanza de vida al nacer'],['esperanza de vida','esperanza de vida al nacer']),
 'historical_growth_pc':(['Crecimiento del PIB real por habitante (histórico)'],['crecimiento del pib real por habitante','crecimiento historico del pib real por habitante']),
 'brent':(['Precio spot del petróleo BRENT'],['precio del brent','precio spot del brent','precio del petroleo brent','precio spot del petroleo brent']),
 'wti':(['Precio spot del petróleo WTI'],['precio del wti','precio spot del wti','precio del petroleo wti']),
 'household':(['ECV_UNEXPECTED_EXPENSE_HOUSEHOLDS'],['hogares incapaces de afrontar gastos imprevistos','hogares sin capacidad para gastos imprevistos']),
 'persons':(['ECV_UNEXPECTED_EXPENSE_PERSONS'],['personas incapaces de afrontar gastos imprevistos','personas sin capacidad para gastos imprevistos']),
 'migration':(['DEM_NET_MIGRATION_ADJUSTED'],['saldo migratorio ajustado','migracion neta ajustada']),
 'natural':(['DEM_NATURAL_CHANGE'],['saldo vegetativo','crecimiento natural de la poblacion','saldo natural']),
}
IND_TO_FAMILY={norm(ind):k for k,(inds,als) in FAMILIES.items() for ind in inds}
# Names in DB plus Spanish synonyms (not a whitelist). ISO tokens are accepted only in uppercase.
EXTRA_GEO={
'WORLD':['mundo','mundial','mundiales','global','conjunto del mundo','economia mundial'],
'EUR':['europa','europeo','europea','europeos','europeas','continente europeo'],
'ASIA':['asia','asiatico','asiatica','asiaticos','asiaticas'],
'AFR':['africa','africano','africana','africanos','africanas'],
'AMR':['america','americas','continente americano'],'LAC':['america latina','latinoamerica','america latina y el caribe','latinoamericano','latinoamericana'],
'NAM':['america del norte','norteamerica'],'OCE':['oceania'],'EAS':['asia oriental','este de asia'],'SAS':['asia meridional','sur de asia'],'SEA':['sudeste asiatico','sudeste de asia'],'WAS':['asia occidental','oeste de asia'],
'EA':['zona euro','eurozona','area del euro','zona del euro'],'EU27_2020':['union europea','ue-27','ue 27','ue','union europea de 27'],
'OED':['ocde'],'USA':['estados unidos','eeuu','ee. uu.','ee.uu.','estadounidense','estadounidenses'],
'GBR':['reino unido','gran bretana','britanica','britanico'],'ESP':['espana','espanola','espanol','espanoles'],'DEU':['alemania','aleman','alemana'],'FRA':['francia','frances','francesa'],'PRT':['portugal','portugues','portuguesa'],'ITA':['italia','italiano','italiana'],'NLD':['paises bajos','holanda','neerlandes','neerlandesa'],'GRC':['grecia'],'BEL':['belgica'],'CHE':['suiza'],'SWE':['suecia'],'FIN':['finlandia'],'DNK':['dinamarca','danes','danesa'],'NOR':['noruega','noruego','noruega'],'AUT':['austria'],'CZE':['chequia','republica checa'],'POL':['polonia'],'HUN':['hungria'],'ROU':['rumania'],'RUS':['rusia'],'UKR':['ucrania'],'TUR':['turquia'],'CHN':['china'],'JPN':['japon','japones','japonesa'],'KOR':['corea del sur'],'PRK':['corea del norte'],'IND':['india'],'IDN':['indonesia'],'MYS':['malasia'],'SGP':['singapur'],'AUS':['australia'],'NZL':['nueva zelanda'],'MEX':['mexico','mexicano','mexicana'],'BRA':['brasil','brasileno','brasilena'],'ARG':['argentina'],'CHL':['chile'],'COL':['colombia'],'PER':['peru'],'VEN':['venezuela'],'CAN':['canada'],'ZAF':['sudafrica'],'EGY':['egipto'],'MAR':['marruecos'],'DZA':['argelia'],'SAU':['arabia saudita','arabia saudi'],'ISR':['israel'],'IRN':['iran'],'IRQ':['irak'],'VNM':['vietnam'],'THA':['tailandia'],'PHL':['filipinas'],'OIL_BRENT':['brent'],'OIL_WTI':['wti']
}
AGGREGATES={'WORLD','EUR','ASIA','AFR','AMR','LAC','NAM','OCE','EAS','SAS','SEA','WAS','EA','EU27_2020','OED'}
@dataclass(frozen=True)
class Series:
 series_id:str;geo_id:str;geo_name:str;dataset:str;indicator:str;unit:str;frequency:str;base_year:int|None;start:str;end:str;n:int;statuses:tuple;source_urls:tuple;local_paths:tuple;family:str
 @property
 def group(self):return (self.dataset,self.indicator,self.unit,self.frequency,self.base_year)
class Catalogue:
 def __init__(self,path=DB):
  self.path=Path(path).resolve();self.db=sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True);self.db.row_factory=sqlite3.Row;self.db.execute('pragma query_only=ON')
  self.series=[];self.bygeo=defaultdict(list);self.geo_alias=defaultdict(set);self.metric_alias=defaultdict(set)
  # A single series_id can have more than one frequency (the primary key is series_id+period). Partition by definitions.
  for r in self.db.execute("""SELECT series_id,geo_id,min(geo_name) geo_name,dataset,indicator,unit,frequency,base_year,min(period) start,max(period) end,count(*) n,
  group_concat(distinct status) statuses,group_concat(distinct source_url,char(31)) urls FROM observations GROUP BY series_id,geo_id,dataset,indicator,unit,frequency,base_year""".replace('group_concat(distinct source_url,char(31))','group_concat(distinct source_url)')):
   # URLs can contain commas: build exact metadata per group separately below; group_concat only for status.
   ind=r['indicator'];f=IND_TO_FAMILY.get(norm(ind),'exact:'+norm(ind))
   sq=self.db.execute('select distinct source_url,local_path from observations where series_id=? and frequency=? and dataset=? and indicator=? and unit=? and base_year is ?', (r['series_id'],r['frequency'],r['dataset'],ind,r['unit'],r['base_year'])).fetchall()
   s=Series(r['series_id'],r['geo_id'],r['geo_name'],r['dataset'],ind,r['unit'],r['frequency'],r['base_year'],r['start'],r['end'],r['n'],tuple(sorted(set((r['statuses'] or '').split(',')))),tuple(sorted({a[0] for a in sq if a[0]})),tuple(sorted({a[1] for a in sq if a[1]})),f)
   self.series.append(s);self.bygeo[s.geo_id].append(s)
   if len(norm(ind))>=4:self.metric_alias[norm(ind)].add(f)
  for g,n in self.db.execute('select distinct geo_id,geo_name from observations'):
   if n and len(norm(n))>=4 and norm(n)!=norm(g):self.geo_alias[norm(n)].add(g)
  for g,als in EXTRA_GEO.items():
   if g in self.bygeo:
    for a in als:self.geo_alias[norm(a)].add(g)
  for family,(_,als) in FAMILIES.items():
   for a in als:self.metric_alias[norm(a)].add(family)
  self.geo_names={g:(EXTRA_GEO[g][0].title() if g in EXTRA_GEO else ss[0].geo_name) for g,ss in self.bygeo.items()}
 def _find(self,q,mapping):
  n=norm(q);hits=[]
  for a,ids in mapping.items():
   for p,z in span_matches(n,a):hits.append((p,z,ids))
  hits=[(a,b,ids) for a,b,ids in hits if not any(x<=a and b<=y and y-x>b-a for x,y,_ in hits)]
  return sorted(hits,key=lambda x:(x[0],-x[1]))
 def geos(self,q):
  hits=self._find(q,self.geo_alias)
  for m in re.finditer(r'(?<!\w)[A-Z]{3}(?!\w)',q):
   if m.group() in self.bygeo and m.group() not in ('PIB','IPC','PNB','PPA'):hits.append((m.start(),m.end(),{m.group()}))
  hits.sort(key=lambda x:x[0]);out=[]
  for _,_,ids in hits:
   if len(ids)!=1:raise ValueError('territorio ambiguo: '+', '.join(sorted(ids)))
   g=next(iter(ids))
   if g not in out:out.append(g)
  return tuple(out)
 def metrics(self,q):
  hits=self._find(q,self.metric_alias);out=[]
  for _,_,ids in hits:
   for a in sorted(ids):
    if a not in out:out.append(a)
  return tuple(out)
 def rows(self,s,periods):
  # All dimensions fixed to catalogue record. No LLM-generated SQL.
  if not periods:return []
  p=','.join('?' for _ in periods)
  return [dict(r) for r in self.db.execute('select * from observations where series_id=? and geo_id=? and dataset=? and indicator=? and unit=? and frequency=? and base_year is ? and period in ('+p+') order by period',(s.series_id,s.geo_id,s.dataset,s.indicator,s.unit,s.frequency,s.base_year,*periods))]
 def export(self):
  def kind(g):
   if g in AGGREGATES:return 'agregado publicado'
   if g.startswith('FIRM_'):return 'empresa'
   if g.startswith('US_TX_'):return 'localidad de Texas'
   if g.startswith('OIL_'):return 'materia prima'
   if len(g)==3 and g.isalpha():return 'identificador nacional o territorial (no validado ISO)'
   return 'otro identificador'
  return {'series_groups':len(self.series),'unique_series_ids':len({s.series_id for s in self.series}),'geo_ids':len(self.bygeo),'observations':sum(s.n for s in self.series),'series':[dict(asdict(s),geo_kind=kind(s.geo_id)) for s in self.series]}
