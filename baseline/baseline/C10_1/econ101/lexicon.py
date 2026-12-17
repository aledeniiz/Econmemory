"""C09 retained bilingual concept projection, from archived retrieve.py. No reference question access."""
import re, json, collections, os, unicodedata
from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def fold(s):
 s=re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).replace('\u00ad','')).strip()
 return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))
STOP=set('a al de del el la los las un una unos unas y o en por para con que como cual cuales se es son su sus sobre durante entre donde si puede pueden hay esto esta ese esa tiene tienen mas the a an of in is are to and or for from it this these those does do can should would as on what how why when which by'.split())
def toks(s):return [w for w in re.findall(r'(?u)\b[\w][\w-]*\b',fold(s)) if w not in STOP and len(w)>1]
@lru_cache(maxsize=1)
def lexicon():
 pairs=[]
 for x in json.load(open(ROOT/'data/cycle03_parallel.json')):
  if x.get('term_es') and x.get('term_en'):pairs.append((fold(x['term_es']),x['term_en']))
 cat=json.load(open(ROOT/'data/semantic_catalog_036.json'))['concepts']
 lab=collections.defaultdict(list)
 for f in ('semantic_bilingual_layer_038.json','semantic_bilingual_layer_039.json'):
  for k,v in json.load(open(ROOT/'data'/f))['labels'].items():lab[k]+=v.get('aliases_es',[])
 for k,v in cat.items():
  en=(v.get('term_forms_en') or [k.split(':')[-1].replace('_',' ')])[0]
  pairs += [(fold(x),en) for x in v.get('aliases_es',[])+lab[k] if len(fold(x))>=4]
 # General bilingual glossary expansion across domains; not question-specific answers.
 pairs += [(fold(a),b) for a,b in [
 ('rendimiento','yield'),('bonos','bonds'),('moneda','currency'),('sistema bancario','banking system'),('quiebras bancarias','bank failures banking panics'),('liquidez','liquidity'),('garantia','collateral'),('reservas minimas','minimum reserve requirements'),('pobreza','poverty'),('mediana','median'),('renta equivalente','equivalised disposable income'),('produccion','output'),('rama','industry sector'),('horas trabajadas','hours worked'),('empresas innovadoras','innovative enterprises'),('innovacion','innovation'),('prototipo','prototype'),('consumo final energetico','final energy consumption'),('consumo no energetico','non-energy use'),('balance energetico','energy balance'),('exportacion','export'),('importacion','import'),('comercio exterior','international trade'),('valoracion aduanera','customs valuation'),('transporte maritimo','maritime shipping freight'),('seguro','insurance'),('precio de productor','producer price'),('precio industrial','industrial producer price'),('salario','wage'),('cotizaciones sociales','social contributions'),('valor añadido bruto','gross value added'),('renta disponible','disposable income'),('tasa de ahorro','saving rate'),('ajuste por pensiones','pension entitlement adjustment'),('renta','income'),('crédito','credit'),('empleo','employment'),('trabajo','labour'),('desigualdad','inequality'),('capital','capital'),('competencia','competition'),('coste marginal','marginal cost'),('escala','scale'),('desempleo','unemployment'),('ahorro','saving'),('inversion','investment'),('saldo primario','primary balance'),('coste de los intereses','interest expenditure'),('intereses','interest'),('oferta','supply'),('demanda','demand'),('crecimiento','growth'),('tasa de variacion','growth rate'),('remuneracion','compensation'),('bienes','goods'),('servicios','services'),('precios','prices'),('educacion','education'),('abandono escolar','early leavers education'),('formacion','training'),('riesgo','risk'),('contabilidad nacional','national accounts'),('deficit','deficit'),('deuda','debt'),('consumidor','consumer'),('mercado interior','domestic market'),('productividad','productivity')]]
 return sorted(set(pairs),key=lambda p:(-len(p[0]),p))
@lru_cache(maxsize=4096)
def projection(q):
 n=fold(q);occ=[];out=[]
 for es,en in lexicon():
  for m in re.finditer(r'(?<!\w)'+re.escape(es)+r'(?!\w)',n):
   if any(m.start()<b and m.end()>a for a,b in occ):continue
   occ.append(m.span());out.append((m.start(),en))
 inst=re.findall(r'\b(?:Eurostat|INE|BCE|ECB|BLS|BEA|Fed|FMI|IMF|OCDE|OECD|PEPP|PIB|VAB|PII|CIF|FOB|CPS|PPI|IPC|IPCA|AROPE|HICP)\b',q,re.I)
 return ' '.join(dict.fromkeys([en for _,en in sorted(out)]+inst))
def facets(q):
 # Keep parent scope in every query; split only independent interrogatives.
 parts=[x.strip(' ¿,;') for x in re.split(r'\?\s*(?=¿|[A-ZÁÉÍÓÚ])|;\s*(?=¿)|\s+y\s+(?=(?:que|cual|como|por que|cuanto|si)\b)',q,flags=re.I) if len(toks(x))>=int(os.environ.get("C09_FACET_MIN","2"))]
 return parts[:4] or [q]
