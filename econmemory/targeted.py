"""Small C19 additions. No new facts or data sources."""
import re,json,collections
from .plan_refine import norm
from .quant import Insufficient
# Coverage refusals are not evidence of absence. Retry only an explicit
# quantitative task with a coverage refusal or the standard order of a quotient.
def retryable(task,ambiguities):
    if task['kind']!='missing':return False
    q=norm(task['question']);reason=norm(str(task['spec'].get('reason','')))
    metric=any(w in q for w in ('tasa','inflacion','pib','desempleo','ratio','cociente','exportacion','importacion','poblacion','deuda','precio','crecimiento','productividad','interes','saldo','indicador'))
    requested=bool(re.search(r'\b(19\d\d|20\d\d)\b',q))
    coverage=any(w in reason for w in ('catalog','cobertur','no hay datos','no dispone','no existe una serie','no ofrece','no identifica','no disponible','no acredita'))
    order='cociente' in q and any(w in reason for w in ('orden','reciproco','dividid','numerador','denominador'))
    if not(metric and requested and (coverage or order)):return False
    if ambiguities and not(order and all(any(w in norm(str(x)) for w in ('orden','reciproco','numerador','denominador')) for x in ambiguities)):return False
    return True

RETRY='''Reconsidera SOLO la tarea cuantitativa rechazada. El catálogo no prueba la cobertura temporal; devuelve un AST candidato inequívoco para que Python/SQLite compruebe todas las observaciones. No inventes cifras. En «cociente/ratio entre A y B» el convenio es A/B, en el orden de mención, salvo indicación contraria. Respeta las restricciones originales: indicador, territorio, frecuencia, unidad, nominal/real y fechas. Si existe ambigüedad material no resoluble, devuelve null. No sustituyas por otra serie. Devuelve SOLO {"spec": AST o null}. AST: hoja query family/geos/periods/frequency, opcional dataset/unit/base_year; unario mean/min/max/sum/delta/percent_change/cagr/compound/rank con input; binario difference/ratio/add/multiply con left/right. Compound usa todos los años inclusive.\n'''
def recover_missing(plan,question,quant,call,catalog,parse):
    if not call:return plan,[]
    changed=[]; tasks=plan['tasks']
    # At most one extra planning call per question. If the first plan proposed
    # a candidate, no retry is necessary, but it must pass the same calculator.
    retried=False
    for i,t in enumerate(tasks):
        if not retryable(t,plan['ambiguities']):continue
        candidate=t['spec'].get('candidate')
        try:
            if candidate is None:
                if retried:continue
                retried=True
                raw=parse(call('coverage_retry',RETRY+catalog+'\n'+json.dumps({'question':question,'task':t},ensure_ascii=False),1000))
                candidate=raw.get('spec') if isinstance(raw,dict) else None
            if candidate is None:continue
            if not isinstance(candidate,dict):continue
            quant.run(candidate)
        except (ValueError,TypeError,KeyError,RuntimeError) as e:
            changed.append({'task':t['id'],'kind':'coverage_probe_rejected','reason':str(e)})
            continue
        tasks[i]=dict(t,kind='quant',spec=candidate)
        changed.append({'task':t['id'],'kind':'coverage_probe_verified','ast':candidate})
    return plan,changed

def compare_requested(question):
    return bool(re.search(r'\b(compar\w*|contrast\w*|diferenci\w*|similitud\w*|semejanz\w*|frente a|en comun)\b',norm(question)))
COMPARE='''Selecciona hasta 3 pares de afirmaciones ya verificadas que mejor CONTRASTEN los dos episodios respecto a la pregunta. No redactes nuevas afirmaciones ni hagas inferencias. Devuelve SOLO {"pairs":[{"left":"t1:c1","right":"t2:c1"}]}. Ambos IDs deben existir y pertenecer a lados diferentes. Prioriza el mecanismo o respuesta de política solicitado. Si no hay pareja comparable, pairs=[].\n'''
def contrast(parts,question,call,parse):
    docs=[p for p in parts if p['kind']=='doc' and p.get('claims')]
    if len(docs)!=2 or not compare_requested(question) or not call:return '',[]
    sides=[{p['id']+':'+c['id']:c for c in p['claims']} for p in docs]
    try:
        x=parse(call('contrast',COMPARE+json.dumps({'question':question,'sides':[{k:v['text'] for k,v in d.items()} for d in sides]},ensure_ascii=False),300))
        pairs=x.get('pairs',[]) if isinstance(x,dict) else []
        if not isinstance(pairs,list):return '',[]
    except (ValueError,TypeError,KeyError,RuntimeError):return '',[]
    result=[];used=[]
    def render(k,c):
        return c['text']+' '+' '.join('['+k.split(':')[0]+':'+e['ref']+']' for e in c['evidence'])
    for p in pairs[:3]:
        if not isinstance(p,dict):continue
        l,r=p.get('left'),p.get('right')
        if not isinstance(l,str) or not isinstance(r,str) or l not in sides[0] or r not in sides[1] or [l,r] in used:continue
        used.append([l,r]);result.append(render(l,sides[0][l])+' En el otro episodio: '+render(r,sides[1][r]))
    return ('Contraste directo:\n'+'\n\n'.join(result) if result else ''),used
