"""Read-only, typed statistical queries. Never accepts arbitrary SQL from a model."""
import sqlite3, re, unicodedata, json
from pathlib import Path
from decimal import Decimal as D
from dataclasses import dataclass,asdict
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def match(s,p):return bool(re.search(r'(?<!\w)'+re.escape(norm(p))+r'(?!\w)',s))
# Each mapping deliberately retains the original source's indicator identifier.
CAT={
'trade':('WDI_TRADE_030','TRADE_GOODS_SERVICES_GDP_SHARE','apertura comercial|comercio de bienes y servicios|comercio total|peso del comercio|apertura exterior'),
'exports':('WDI_TRADE_030','EXPORTS_GOODS_SERVICES_GDP_SHARE','exportaciones de bienes y servicios|exportaciones sobre el pib|peso de las exportaciones|exportaciones como porcentaje del pib'),
'imports':('WDI_TRADE_030','IMPORTS_GOODS_SERVICES_GDP_SHARE','importaciones de bienes y servicios|importaciones sobre el pib|peso de las importaciones|importaciones como porcentaje del pib'),
'debt':('EUROSTAT_EDP_024','GENERAL_GOVERNMENT_GROSS_DEBT_EDP','deuda publica|deuda pde|deuda bruta de las administraciones publicas|deuda del gobierno general|ratio de deuda publica'),
'energy':('EUROSTAT_ENERGY_DEP_027','ENERGY_IMPORT_DEPENDENCY_TOTAL','dependencia energetica|dependencia de las importaciones energeticas|dependencia exterior de energia'),
'rd':('EUROSTAT_GERD_026','GROSS_DOMESTIC_EXPENDITURE_RD','gasto en i+d|gasto en investigacion y desarrollo|esfuerzo en i+d|inversion en i+d'),
'growth':('WVD_WDI_EXCERPT','Crecimiento del PIB real','crecimiento del pib real|crecimiento economico|tasa de crecimiento real|crecimiento real del pib'),
'inflation':('WVD_WDI_EXCERPT','Inflación IPC','inflacion ipc|inflacion anual|tasa de inflacion|inflacion de precios de consumo'),
'life':('GAPMINDER_EXCERPT','Esperanza de vida al nacer','esperanza de vida al nacer|esperanza de vida'),
'fertility':('WDI_FERTILITY_PACKAGE','Tasa de fecundidad total','tasa de fecundidad total|fecundidad|hijos por mujer'),
'population':('FRDP_SPAIN_2025','Población','poblacion espanola|poblacion de espana|poblacion'),
'output':('FRDP_SPAIN_2025','PIB real (índice de volumen)','indice de volumen del pib real|pib real indice|indice del pib real'),
'outputnom':('FRDP_SPAIN_2025','PIB nominal','pib nominal|producto interior bruto nominal'),
'histunemp':('INTERWAR_INDUSTRIAL_UNEMP_TABLE','Desempleo industrial (histórico)','desempleo industrial|paro industrial'),
'histgrowth':('INTERWAR_MPD2018_TABLE','Crecimiento del PIB real por habitante (histórico)','crecimiento historico del pib real por habitante|crecimiento del pib real por habitante'),
'histprices':('MINNFED_CPI_TABLE','Inflación histórica IPC','inflacion historica ipc|inflacion historica'),
'migration':('EUROSTAT_DEMOGRAPHIC_BALANCE_029','DEM_NET_MIGRATION_ADJUSTED','saldo migratorio ajustado|migracion neta ajustada'),
'natural':('EUROSTAT_DEMOGRAPHIC_BALANCE_029','DEM_NATURAL_CHANGE','saldo vegetativo|crecimiento natural de la poblacion|saldo natural'),
'household':('INE_ECV_029','ECV_UNEXPECTED_EXPENSE_HOUSEHOLDS','hogares incapaces de afrontar gastos imprevistos|hogares sin capacidad para gastos imprevistos'),
'persons':('INE_ECV_029','ECV_UNEXPECTED_EXPENSE_PERSONS','personas incapaces de afrontar gastos imprevistos|personas sin capacidad para gastos imprevistos'),
'brent':('EIA_OIL_DATAHUB','Precio spot del petróleo BRENT','precio spot del brent|precio del brent|petroleo brent'),
'wti':('EIA_OIL_DATAHUB','Precio spot del petróleo WTI','precio spot del wti|precio del wti|petroleo wti'),
 'unemployment':('FRED_SEED','UNEMPLOYMENT_15PLUS','tasa de paro|tasa de desempleo|desempleo total|paro'),
 'gdppc':('FRED_008_EXCERPT','PIB real por habitante','pib real por habitante|pib per capita real|producto interior bruto real por habitante'),
 'gdppc_index':('FRDP_SPAIN_2025','PIB real por habitante (índice de volumen)','indice del pib real por habitante|indice de volumen del pib real por habitante'),
 'gdppc_ppp':('GAPMINDER_EXCERPT','PIB por habitante PPA','pib por habitante ppa|pib per capita ppa'),

}
GEO={'ESP':'España','PRT':'Portugal','FRA':'Francia','DEU':'Alemania','ITA':'Italia','NLD':'Países Bajos','USA':'Estados Unidos','GBR':'Reino Unido','JPN':'Japón','KOR':'Corea del Sur','BRA':'Brasil','MEX':'México','CHN':'China','IND':'India','DNK':'Dinamarca','NOR':'Noruega','ARG':'Argentina','AUS':'Australia','CAN':'Canadá','CHL':'Chile','COL':'Colombia','EGY':'Egipto','IDN':'Indonesia','NGA':'Nigeria','RUS':'Rusia','TUR':'Turquía','VNM':'Vietnam','ZAF':'Sudáfrica','AUT':'Austria','EA':'zona euro','EU27_2020':'UE-27','OIL_BRENT':'Brent','OIL_WTI':'WTI'}
ALIASES={k:[v] for k,v in GEO.items()}
for k,terms in {'FRA':['francesa','frances'],'DEU':['alemana','aleman'],'PRT':['portuguesa','portugues'],'ITA':['italiana','italiano'],'GBR':['britanica','britanico'],'JPN':['japonesa','japones'],'CHN':['china','chino'],'BRA':['brasilena','brasileno'],'MEX':['mexicana','mexicano'],'IND':['india','indio'],'DNK':['danesa','danes'],'NOR':['noruega','noruego'],'NLD':['neerlandesa','neerlandes'],'USA':['estadounidense']}.items():ALIASES[k]+=terms
ALIASES['USA']+=['EEUU','EE. UU.','EE.UU.','Estados Unidos de América'];ALIASES['NLD']+=['Holanda'];ALIASES['GBR']+=['Gran Bretaña'];ALIASES['ESP']+=['española','español'];ALIASES['EU27_2020']+=['Unión Europea']
OPS={'value','pair','diff','growth','mean','trend','max','min','balance','opening','winner'}
RATE_KEYS={'trade','exports','imports','debt','energy','rd','growth','inflation','histunemp','histgrowth','histprices','household','persons','balance','opening','unemployment'}
@dataclass(frozen=True)
class Plan:
 metric:str
 geos:tuple
 years:tuple
 op:str
 frequency:str='A'
@dataclass
class Result:
 value:object
 unit:str
 rows:list
 operation:str
 note:str
class Refusal(ValueError):pass
class Warehouse:
 def __init__(self,path):
  self.path=Path(path).resolve();self.db=sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True);self.db.row_factory=sqlite3.Row
  self.db.execute('pragma query_only=ON')
 def rows(self,metric,geo,year,freq='A'):
  if metric not in CAT or geo not in GEO or type(year)!=int or freq!='A':raise Refusal('dimensión no permitida')
  dataset,ind,_=CAT[metric]
  r=self.db.execute('select * from observations where dataset=? and indicator=? and geo_id=? and period=? and frequency=?',(dataset,ind,geo,f'{year:04d}-01-01',freq)).fetchall()
  if not r:
   fallback={'growth':('FRED_SEED','REAL_GDP_GROWTH'),'inflation':('FRED_SEED','CPI_INFLATION'),'unemployment':('FRED_008_EXCERPT','Desempleo')}.get(metric)
   if fallback:r=self.db.execute('select * from observations where dataset=? and indicator=? and geo_id=? and period=? and frequency=?',(*fallback,geo,f'{year:04d}-01-01',freq)).fetchall()
  if len(r)!=1:raise Refusal(f'no existe una observación anual única: {metric}/{geo}/{year}')
  a=dict(r[0]);a['value']=str(a['value']);return a
 def execute(self,p):
  if not isinstance(p,Plan) or p.op not in OPS or p.frequency!='A' or len(p.geos) not in (1,2) or len(p.years) not in (1,2) or any(type(y)!=int or not 1800<=y<=2100 for y in p.years):raise Refusal('plan inválido')
  if len(set(p.geos))!=len(p.geos):raise Refusal('entidades duplicadas')
  if p.op in {'balance','opening'}:
   if len(p.geos)!=1 or len(p.years)!=1 or p.metric!=p.op:raise Refusal('dimensiones de composición inválidas')
   a,b=[self.rows(m,p.geos[0],p.years[0]) for m in ['exports','imports']]
   if any(a[k]!=b[k] for k in ('geo_id','period','unit','frequency','dataset','base_year')):raise Refusal('incompatibilidad')
   val=D(a['value'])+D(b['value']) if p.op=='opening' else D(a['value'])-D(b['value'])
   return Result(str(val),a['unit'],[a,b],p.op,'Bienes y servicios; no equivale a cuenta corriente.')
  if p.metric not in CAT:raise Refusal('indicador no disponible')
  if len(p.geos)==2 and len(p.years)!=1:raise Refusal('comparación múltiple no soportada')
  if p.op in ('mean','max','min','trend'):
   if len(p.years)!=2 or len(p.geos)!=1 or not 0<p.years[1]-p.years[0]<=50:raise Refusal('intervalo inválido')
   ys=range(p.years[0],p.years[1]+1)
  else:ys=p.years
  r=[self.rows(p.metric,g,y) for g in p.geos for y in ys]
  if any(any(a[k]!=r[0][k] for k in ('indicator','unit','frequency','dataset','base_year','status')) for a in r):raise Refusal('series incompatibles')
  v=[D(a['value']) for a in r];unit=r[0]['unit'];note='Instantánea local; no es una consulta en vivo.'
  if p.op=='value' and len(v)==1:z=v[0]
  elif p.op=='pair' and len(v)==2:z=[str(x) for x in v]
  elif p.op=='diff' and len(v)==2:z=v[1]-v[0];unit='puntos porcentuales' if p.metric in RATE_KEYS else unit
  elif p.op=='winner' and len(v)==2 and len(p.geos)==2:z={'winner':p.geos[1] if v[1]>v[0] else p.geos[0] if v[0]>v[1] else 'empate','gap':str(abs(v[1]-v[0]))};unit='puntos porcentuales' if p.metric in RATE_KEYS else unit
  elif p.op=='growth' and len(v)==2 and len(p.geos)==1 and p.metric not in RATE_KEYS and v[0]>0:z=(v[1]/v[0]-1)*100;unit='% de variación relativa'
  elif p.op=='mean':z=sum(v)/len(v);note+=' Media aritmética de observaciones anuales completas, no ponderada.'
  elif p.op in ('max','min'):
   value=(max if p.op=='max' else min)(v);z={'value':str(value),'years':[int(a['period'][:4]) for a,x in zip(r,v) if x==value]}
  elif p.op=='trend':z={'direction':'sube' if v[-1]>v[0] else 'baja' if v[-1]<v[0] else 'igual','monotonic':all(x<=y for x,y in zip(v,v[1:])) or all(x>=y for x,y in zip(v,v[1:])),'delta':str(v[-1]-v[0])};unit='puntos porcentuales' if p.metric in RATE_KEYS else unit
  else:raise Refusal('operación/dimensiones no compatibles')
  return Result(str(z) if isinstance(z,D) else z,unit,r,p.op,note)
def parse(q):
 n=norm(q)
 # Guard explicit subannual periods, even if the metric alias is otherwise annual.
 if re.search(r'\b(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre|quincena|semestre|trimestre)\b',n):raise Refusal('frecuencia subanual no admitida por C13')
 # Meaning-preserving canonicalizations; not substitution of concepts or values.
 if re.search(r'\b(ritmo|tasa|cuanto|porcentaje)\b',n) and re.search(r'\b(crecio|aumento|vario|crecimiento)\b',n) and re.search(r'\bpib real\b',n) and not re.search(r'\b(habitante|per capita|indice|entre|desde|crecimiento del pib real)\b',n):n=re.sub(r'\bpib real\b','crecimiento del pib real',n,count=1)
 if re.search(r'\b(porcentaje|proporcion|parte|peso)\b',n) and re.search(r'\b(destinaba|destino|dedicaba|dedico|invertia|invirtio|gasto)\b',n):n=re.sub(r'\binvestigacion y desarrollo\b','gasto en investigacion y desarrollo',n)
 if re.search(r'\b(drop table|delete from|insert into|alter table|update observations|pragma)\b',n):raise Refusal('consulta fuera del lenguaje económico permitido')
 # Guard rather than silently substitute a requested definition, date or unit.
 if re.search(r'\b(trimestre|mensual|mes de|moneda local|gobierno central|cuenta corriente|prevision|pronostico|202[78]|hoy|actualmente|ultimo dato|ultima cifra)\b',n):raise Refusal('falta cobertura explícita o frecuencia distinta')
 if re.search(r'\b(saldo comercial|saldo de bienes y servicios|balanza comercial)\b',n):m='balance'
 elif re.search(r'\b(suma de exportaciones e importaciones|sumando exportaciones e importaciones)\b',n):m='opening'
 else:
  hits=[(h.start(),h.end(),k) for k,(_,_,als) in CAT.items() for a in als.split('|') for h in re.finditer(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',n)]
  # Only discard a shorter alias when its character span is strictly contained
  # in a longer alias. Independent mentions are NOT silently collapsed.
  hits=[(a,b,k) for a,b,k in hits if not any(x<=a and b<=y and y-x>b-a for x,y,_ in hits)]
  if len({k for _,_,k in hits})!=1:raise Refusal('indicador ausente o múltiple')
  m=hits[0][2]
 if (m in ('exports','imports','trade','balance','opening') and re.search(r'\b(euros|dolares|toneladas|solo bienes|mercancias)\b',n)):raise Refusal('unidad/cobertura incompatibles')
 if re.search(r'\b(primero menos segundo|primera menos segunda|correlacion|causalidad|predice|proyecta)\b',n):raise Refusal('operación no validada')
 if m=='gdppc' and re.search(r'\b(ppa|paridad|euros|nominal)\b',n):raise Refusal('base incompatibles')
 if m=='debt' and re.search(r'\b(euros|nominal|millones)\b',n):raise Refusal('unidad incompatible')
 spans=[]
 for k,names in ALIASES.items():
  for a in names:
   for hit in re.finditer(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',n):spans.append((hit.start(),k))
 geos=tuple(dict.fromkeys(k for _,k in sorted(spans)))
 if not geos:raise Refusal('territorio no explícito')
 years=tuple(dict.fromkeys(int(a) for a in re.findall(r'\b(?:18|19|20)\d{2}\b',n)))
 if not years:raise Refusal('periodo no explícito')
 if len(geos)>2 or len(years)>2:raise Refusal('demasiadas dimensiones')
 if m in ('balance','opening'):op=m
 elif re.search(r'\b(media|promedio)\b',n):op='mean'
 elif re.search(r'\b(maximo|mayor valor|pico)\b',n) and len(geos)==1 and len(years)==2:op='max'
 elif re.search(r'\b(minimo|menor valor)\b',n) and len(geos)==1 and len(years)==2:op='min'
 elif re.search(r'\b(tendencia|evolucion|monotona)\b',n):op='trend'
 elif re.search(r'\b(cual.*mayor|quien.*mayor|que pais.*mayor|cual.*superior)\b',n) and len(geos)==2:op='winner'
 elif re.search(r'\b(variacion relativa|crecio en porcentaje|cambio porcentual)\b',n):op='growth'
 elif re.search(r'\b(diferencia|puntos porcentuales|cuanto cambio|variacion absoluta|brecha|cuanto aumento)\b',n):op='diff'
 elif len(geos)==2 or len(years)==2:op='pair'
 else:op='value'
 if op=='diff' and ('resta' not in n and re.search(r'\b(primero menos segundo|primera menos segunda)\b',n)):raise Refusal('dirección distinta no soportada')
 return Plan(m,geos,years,op)
def solve(db,q):return db.execute(parse(q))
