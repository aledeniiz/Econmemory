from econmemory.engine import Engine
from decimal import Decimal
def leaf(geo):return {'op':'query','family':'growth','geos':[geo],'periods':['2005'],'frequency':'A'}
def t(i,geo):return {'id':i,'kind':'quant','question':'Crecimiento','depends_on':[],'spec':leaf(geo)}
def missing():return {'tasks':[{'id':'t1','kind':'missing','question':'Falta definición','depends_on':[],'spec':{'reason':'Catálogo no acredita cobertura'}}],'ambiguities':[]}
def test_rank_separate_leaves():
 r=Engine().answer('Ordena de menor a mayor el crecimiento real anual de Vietnam, Indonesia y Tailandia en 2005.',plan={'tasks':[t('t1','VNM'),t('t2','IDN'),t('t3','THA')],'ambiguities':[]})
 assert len(r['components'])==1 and [x['geo'] for x in r['components'][0]['rows']]==['THA','IDN','VNM']
def test_ratio_current_usd():
 r=Engine().answer('Calcula el cociente entre exportaciones e importaciones de bienes y servicios de Malasia en 2002, en dólares corrientes.',plan=missing())
 assert r['status']=='supported' and r['components'][0]['unit']=='ratio'
def test_inflation_difference():
 r=Engine().answer('¿En cuántos puntos porcentuales superó o quedó por debajo la inflación IPC de Nueva Zelanda respecto a Australia en 1989?',plan=missing())
 assert r['status']=='supported' and Decimal(r['components'][0]['rows'][0]['value'])==Decimal('-1.81790697689325')
def test_inflation_missing_period():
 r=Engine().answer('¿Cuántos puntos porcentuales fue la inflación IPC de Nueva Zelanda respecto a Australia en 1901?',plan=missing())
 assert r['status']=='insufficient'
def test_no_unsupported_definition():
 r=Engine().answer('¿Cuántos puntos porcentuales fue la inflación IPC subyacente de Nueva Zelanda respecto a Australia en 1989?',plan=missing())
 assert r['status']=='insufficient'
def test_ratio_new_country():
 r=Engine().answer('Calcula el cociente entre importaciones y exportaciones de bienes y servicios de Chile en 2004 en dólares corrientes.',plan=missing())
 assert r['status']=='supported' and Decimal(r['components'][0]['rows'][0]['value'])<1
def test_redundant_observation_not_causal_limit():
 from econmemory.final_patch import redundant_numeric_unknown
 from econmemory.quant import Quant
 q=Quant();part=q.run({'op':'query','family':'inflation','geos':['USA'],'periods':['1978','1980'],'frequency':'A','dataset':'WDI'})
 # Country alias from ISO system data and WDI English names.
 assert redundant_numeric_unknown('No se proporcionan las tasas anuales del IPC de inflación de Estados Unidos en 1978 y 1980.',[part],q)
 assert not redundant_numeric_unknown('No se proporcionan los efectos causales sobre la inflación IPC de Estados Unidos en 1978 y 1980.',[part],q)
