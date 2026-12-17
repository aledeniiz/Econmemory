"""Small executable language of economic formulas; separate variable subject from scope.
Only scoped facts extracted from explicit single-scenario templates. No model output trusted as fact."""
import re
from decimal import Decimal as D
from dataclasses import dataclass
from warehouse import norm,Refusal
@dataclass(frozen=True)
class Fact:
 role:str; subject:str; scope:str; unit:str; period:str; base:str; value:D; span:tuple
def apply(op,a,b):
 if (a.scope,a.period,a.base)!=(b.scope,b.period,b.base):raise Refusal('ámbito, periodo o base incompatible')
 if op in ('real_wage','real_return','real_output'):
  roles={'real_wage':('nominal_wage_change','inflation'),'real_return':('nominal_return','inflation'),'real_output':('nominal_output_growth','gdp_deflator_change')}[op]
  if (a.role,b.role)!=roles or a.unit!=b.unit or a.unit!='%' or b.value<=-100 or a.value<-100:raise Refusal('roles/unidades/denominador inválidos')
  return ((100+a.value)/(100+b.value)-1)*100
 if op=='unemployment':
  if (a.role,b.role)!=('unemployed','labour_force') or a.unit!=b.unit or a.unit!='persons' or not 0<=a.value<=b.value or b.value<=0:raise Refusal('recuento inválido')
  return 100*a.value/b.value
 if op=='balance':
  if (a.role,b.role)!=('exports','imports') or a.unit!=b.unit or a.subject!=b.subject:raise Refusal('roles/unidades/entidades incompatibles')
  return a.value-b.value
 raise Refusal('operación desconocida')
# A deliberately narrow full-sentence grammar, no unrestricted normalization.
RULES=[
 ('real_wage','nominal_wage_change','inflation',r'(?:el )?salario nominal (?:sube|aumenta|crece) (?:un )?(?P<a>-?\d+(?:[.,]\d+)?)\s*%',r'(?:los precios|la inflacion|el ipc) (?:suben|sube|aumenta|crece) (?:un )?(?P<b>-?\d+(?:[.,]\d+)?)\s*%',r'(?:variacion|cambio|crecimiento) (?:del )?salario real'),
 ('real_return','nominal_return','inflation',r'(?:el )?(?:rendimiento|tipo de interes) nominal (?:es|alcanza) (?:un )?(?P<a>-?\d+(?:[.,]\d+)?)\s*%',r'(?:la inflacion|el ipc) (?:es|alcanza) (?:un )?(?P<b>-?\d+(?:[.,]\d+)?)\s*%',r'(?:rendimiento|tipo de interes) real'),
 ('real_output','nominal_output_growth','gdp_deflator_change',r'(?:el )?pib nominal (?:crece|aumenta|sube) (?:un )?(?P<a>-?\d+(?:[.,]\d+)?)\s*%',r'(?:el )?deflactor (?:del pib )?(?:crece|aumenta|sube) (?:un )?(?P<b>-?\d+(?:[.,]\d+)?)\s*%',r'(?:crecimiento|variacion) (?:del )?pib real'),
 ('unemployment','unemployed','labour_force',r'(?:hay )?(?P<a>\d+) (?:desempleados|personas desempleadas)',r'(?:una )?poblacion activa de (?P<b>\d+) (?:personas|trabajadores)',r'tasa de (?:paro|desempleo)')]
def compile_question(q):
 n=norm(q)
 # Both facts must be inside one explicit scenario and a single literal year.
 for op,ar,br,A,B,target in RULES:
  whole=r'(?:en|para) (?P<scenario>[a-z ñ]+) (?:en|durante) (?P<year>20\d{2}),?\s+'+A+r'\s*(?:y|, mientras que|, con)\s+'+B+r'[.?!, ]+¿?(?:cual es (?:la|el)|calcula (?:la|el)|que valor tiene (?:la|el)) '+target+r'\??\s*'
  m=re.fullmatch(whole,n)
  if not m:continue
  sc=m['scenario'].strip();year=m['year'];unit='persons' if op=='unemployment' else '%'
  # Explicit single-scenario subject roles may differ; scope must match.
  facts=[Fact(ar,ar,sc,unit,year,'stated single scenario',D(m['a'].replace(',','.')),m.span('a')),Fact(br,br,sc,unit,year,'stated single scenario',D(m['b'].replace(',','.')),m.span('b'))]
  return op,*facts
 raise Refusal('formulación no cubierta por compilador explícito')
def solve(q):
 op,a,b=compile_question(q);return apply(op,a,b)
