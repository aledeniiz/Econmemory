"""Compact lossless catalog: names and exact metadata, not inferred time coverage."""
from functools import cached_property
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Canonical descriptions of the imported WDI indicators (not numerical answers).
WDI={'NY.GDP.MKTP.CD':'GDP current USD','NY.GDP.MKTP.KD':'GDP constant 2015 USD','NY.GDP.PCAP.CD':'GDP per capita current USD','NY.GDP.PCAP.KD':'GDP per capita constant 2015 USD','NY.GDP.MKTP.KD.ZG':'GDP growth annual %','FP.CPI.TOTL.ZG':'Inflation consumer prices annual %','FP.CPI.TOTL':'Consumer price index','SL.UEM.TOTL.ZS':'Unemployment total % total labor force modeled ILO estimate','GC.DOD.TOTL.GD.ZS':'Central government debt total % GDP','NE.TRD.GNFS.ZS':'Trade goods and services % GDP','NE.EXP.GNFS.CD':'Exports of goods and services current USD','NE.IMP.GNFS.CD':'Imports of goods and services current USD','NE.EXP.GNFS.ZS':'Exports of goods and services % GDP','NE.IMP.GNFS.ZS':'Imports of goods and services % GDP','NV.IND.MANF.ZS':'Manufacturing value added % GDP','NV.AGR.TOTL.ZS':'Agriculture forestry and fishing value added % GDP','NE.GDI.TOTL.ZS':'Gross capital formation % GDP','SP.DYN.LE00.IN':'Life expectancy at birth total years','SP.POP.TOTL':'Population total','PA.NUS.FCRF':'Official exchange rate local currency per USD period average','SL.GDP.PCAP.EM.KD':'GDP per person employed constant 2021 PPP dollars','NY.GDP.PCAP.PP.KD':'GDP per capita PPP constant 2021 international dollars','FR.INR.RINR':'Real interest rate','BN.CAB.XOKA.GD.ZS':'Current account balance % GDP'}
def catalog(quant):
 rows=quant.db.execute('select family,dataset,indicator,unit,frequency,base_year,count(*) n from series group by family,dataset,indicator,unit,frequency,base_year order by family,dataset,indicator')
 definitions=[]
 for r in rows:
  f,ds,ind,u,fr,base,n=r; label=WDI.get(ind,'') if ds=='WDI' else ''
  definitions.append('|'.join(str(v) if v is not None else '' for v in (f,ds,ind,u,fr,base,n,label)))
 geos=quant.db.execute('select geo,min(geo_name) name from series group by geo order by geo');names='\n'.join(g+':'+n for g,n in geos)
 return 'family|dataset|indicator|unit|frequency|base_year|n_series|definition\n'+'\n'.join(definitions)+'\nGEOGRAFÍAS (ID:nombre):\n'+names
