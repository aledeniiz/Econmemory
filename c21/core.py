"""Experimental general-purpose C21 engine. Frozen C20 modules are imported read-only."""
from copy import deepcopy
import json,re,time
from econmemory.engine import Engine,parse_json,validate_plan,MISSING
from econmemory.quant import Quant,Insufficient
from econmemory.retrieval import Retriever,norm
from .coverage import CoverageQuant,coverage_note,synthesis,requested_periods

PLAN_ADDENDUM = """
C21: No confundas una pregunta histórica amplia con una pregunta imposible.
Si pide causas, efectos, mecanismo o contexto de un episodio económico, elige
subtareas documentales acotadas por los aspectos naturales de la pregunta.
No exijas que el usuario seleccione de antemano regiones o indicadores si basta
una explicación cualitativa con fuentes. No cuantifiques causalidad sin evidencia.
No conviertas pronósticos ni contrafactuales en hechos observados.
Si pide una evolución Y un extremo, genera la consulta de toda la serie y
una segunda tarea min/max con exactamente la misma hoja. Si pide comparación de
series, usa los mismos indicador, definición, frecuencia y periodos.
Respeta el AST cerrado: max/min tienen únicamente op,input; query sólo admite
op,family,geos,periods,start,end,frequency,dataset,unit,base_year,allow_estimates.
La recuperación parcial se realiza en Python únicamente para hojas query; no
hagas cálculos de todo el intervalo con observaciones incompletas.
"""

QUERY_KEYS={'op','family','geos','periods','start','end','frequency','dataset','unit','base_year','allow_estimates'}
UNARY={'mean','min','max','sum','delta','percent_change','cagr','compound','rank'}
BINARY={'difference','ratio','add','multiply'}

def check_ast(n,depth=0):
    if not isinstance(n,dict) or depth>8:raise Insufficient('AST inválido')
    op=n.get('op')
    if op=='query':
        if set(n)-QUERY_KEYS or not {'family','geos'}<=set(n):raise Insufficient('Campos de consulta inválidos')
        if not (n.get('periods') is not None or ('start' in n and 'end' in n)):raise Insufficient('Falta periodo')
        return
    if op in UNARY:
        allowed={'op','input','limit','descending'} if op=='rank' else {'op','input'}
        if set(n)-allowed or 'input' not in n:raise Insufficient('Campos de operación inválidos')
        check_ast(n['input'],depth+1);return
    if op in BINARY:
        if set(n)!={'op','left','right'}:raise Insufficient('Campos de operación binaria inválidos')
        check_ast(n['left'],depth+1);check_ast(n['right'],depth+1);return
    raise Insufficient('Operación no admitida')

def checked_plan(p):
    p=validate_plan(p)
    for t in p['tasks']:
        if t['kind']=='quant':check_ast(t['spec'])
    return p

def qualitative_scope(task):
    q=norm(task['question']);reason=norm(str(task.get('spec',{}).get('reason','')))
    # Fallback only for a qualitative request rejected merely for breadth.
    # No rescue for prospective, numerical causal, hypothetical or exact values.
    if not re.search(r'\b(alcance|ampli\w*|dimension\w*|faceta\w*|regiones|especific\w*|delimit\w*)\b',reason):return False
    if re.search(r'\b(contrafactual\w*|hipotetic\w*|pronostic\w*|prevision\w*|proyeccion\w*|futur\w*|habria|hubiera|sera|exact\w*|porcentaje|cuanto|cuanta|cifra\w*|tasa\w*|ratio|puntos porcentuales)\b',q):return False
    return bool(re.search(r'\b(por que|como (afecto|influyo|impacto|se produjo|se desarrollo|funciono|surgio|cambio)|causas|efectos|consecuencias|contexto|explica|que (fue|ocurrio|provoco|causo))\b',q))

def enhance_plan(raw,question):
    p=deepcopy(checked_plan(raw));changes=[]
    for t in p['tasks']:
        if t['kind']=='missing' and qualitative_scope(t):
            q=t['question'];years=[int(y) for y in re.findall(r'\b(?:19|20)\d\d\b',q) if int(y)<=2026]
            t.update(kind='doc',spec={'query':q,'variants':[question] if q!=question else [],'years':list(dict.fromkeys(years)),'facets':[]})
            changes.append({'task':t['id'],'kind':'qualitative_scope_rescue'})
        if t['kind']=='doc':
            spec=t['spec'];spec['variants']=list(dict.fromkeys([*spec.get('variants',[]),t['question']]))[:8]
    q=norm(question)
    trend=bool(re.search(r'\b(evolucion\w*|trayectoria|serie|ano a ano|tendencia)\b',q))
    extremum='max' if re.search(r'\b(maximo|pico|mayor valor)\b',q) else 'min' if re.search(r'\b(minimo|menor valor)\b',q) else None
    if trend and extremum and len(p['tasks'])<10:
        candidates=[]
        for t in p['tasks']:
            if t['kind']!='quant':continue
            s=t['spec'];leaf=s.get('input') if s.get('op')==extremum else s if s.get('op')=='query' else None
            if leaf and leaf.get('op')=='query' and len(leaf.get('geos',[]))==1:
                try:
                    if len(requested_periods(leaf))>1:candidates.append((t,leaf))
                except (KeyError,TypeError,ValueError):pass
        # Resolve only an unambiguous single series; don't guess which country or indicator.
        if candidates and all(leaf==candidates[0][1] for _,leaf in candidates):
            t,leaf=candidates[0];exists=[x['spec'] for x in p['tasks'] if x['kind']=='quant']
            n=1;ids={x['id'] for x in p['tasks']}
            while 'c21_'+str(n) in ids:n+=1
            if leaf not in exists:
                p['tasks'].append({'id':'c21_'+str(n),'kind':'quant','question':'Evolución completa de la serie solicitada','depends_on':[],'spec':deepcopy(leaf)})
                changes.append({'kind':'preserve_series_with_extremum'})
            elif not any(x.get('op')==extremum and x.get('input')==leaf for x in exists):
                p['tasks'].append({'id':'c21_'+str(n),'kind':'quant','question':'Extremo de la serie completa solicitada','depends_on':[],'spec':{'op':extremum,'input':deepcopy(leaf)}})
                changes.append({'kind':'preserve_extremum_with_series'})
    return checked_plan(p),changes

class C21Retriever(Retriever):
    """Keep the original candidate packet, then supplement with diverse compatible evidence."""
    def packet(self,needs,budget=24000,coverage=True,temporal=True):
        base=super().packet(needs,budget,coverage,temporal)
        seen={x['id'] for x in base['evidence']};sources={x['source'] for x in base['evidence']}
        size=base['used_bytes'];added=[]
        # Preserve the frozen path; a larger alternate pass cannot evict initial evidence.
        for n in needs:
            if len(added)>=3:break
            for x in self.rank(n['query'],n.get('years',[]),n.get('variants',[]),temporal)[:45]:
                if x['id'] in seen or x['source'] in sources:continue
                if x.get('lexical_score',0)<=0:continue
                row=dict(x,ref='E'+str(len(base['evidence'])+1).zfill(3))
                k=len(json.dumps(row,ensure_ascii=False).encode())
                if size+k>budget+10000:continue
                base['evidence'].append(row);seen.add(row['id']);sources.add(row['source']);added.append(row['id']);size+=k;break
        base['used_bytes']=size;base['budget_bytes']=max(base['budget_bytes'],size);base['c21_diverse_ids']=added
        return base

RETRY_SEARCH = """Reformula una búsqueda documental que no produjo afirmaciones verificadas.
No respondas a la pregunta. Devuelve únicamente JSON {"query":"consulta en inglés","variants":["consulta alternativa inglés o español",...]}. Hasta 5 variantes cortas que busquen mecanismos, términos históricos, instituciones y sinónimos de la misma pregunta. No inventes nombres de fuentes ni hechos y no alteres periodo/territorio. """

class Engine21(Engine):
    def __init__(self):
        # Shared SQLite snapshot opened read-only by C20 Quant, no data duplication.
        self.quant=CoverageQuant();self.strict=Quant();self._retriever=None;self._catalog=None
    @property
    def retriever(self):
        if self._retriever is None:self._retriever=C21Retriever(semantic=False,rerank=True,aliases=True)
        return self._retriever

    def answer(self,question,call=None,plan=None):
        start=time.perf_counter();changes=[];original=[]
        def adapted_call(kind,prompt,out):
            if kind!='plan':return call(kind,prompt,out)
            raw=call(kind,prompt+'\n'+PLAN_ADDENDUM,out)
            try:p=parse_json(raw);checked_plan(p)
            except (ValueError,TypeError,KeyError,RuntimeError) as e:
                raw=call('plan_repair',prompt+'\n'+PLAN_ADDENDUM+'\nCorrige exclusivamente el JSON/AST inválido. Error: '+str(e)+'\nPlan original: '+raw[:9000],out)
                p=checked_plan(parse_json(raw));changes.append({'kind':'schema_retry'})
            original.append(deepcopy(p))
            p,delta=enhance_plan(p,question);changes.extend(delta)
            return json.dumps(p,ensure_ascii=False)
        if plan is not None:
            original.append(deepcopy(plan));plan,delta=enhance_plan(plan,question);changes.extend(delta)
        r=super().answer(question,adapted_call if call else None,plan=plan)
        # One bounded second retrieval attempt per question, only for a failed documentary task.
        # A retry cannot replace verified claims from another task.
        if call and plan is None:
            for i,c in enumerate(r.get('components',[])):
                if c.get('kind')!='doc' or c.get('claims') or c.get('status')!='insufficient':continue
                t=deepcopy((c.get('trace') or {}).get('task'))
                if not t or t.get('kind')!='doc':continue
                old=t['spec']
                try:
                    raw=parse_json(call('retrieval_retry',RETRY_SEARCH+json.dumps({'question':t['question'],'previous':old},ensure_ascii=False),400))
                    q=raw.get('query');vs=raw.get('variants',[])
                    if not isinstance(q,str) or not q.strip() or len(q)>400 or not isinstance(vs,list) or any(not isinstance(x,str) or len(x)>400 for x in vs[:5]):break
                    t['spec']=dict(old,query=q,variants=list(dict.fromkeys([*vs[:5],old['query'],*old.get('variants',[]),t['question']]))[:10])
                    t['depends_on']=[]
                    retry=super().answer(t['question'],call,plan={'tasks':[t],'ambiguities':[]})
                    recovered=retry.get('components',[])
                    if recovered and recovered[0].get('claims'):
                        r['components'][i]=recovered[0]
                        changes.append({'task':c['id'],'kind':'evidence_recovered_after_reformulation'})
                        parts=r['components']
                        r['answer']='\n\n'.join((p['question']+'\n' if len(parts)>1 else '')+p['answer'] for p in parts)
                    else:changes.append({'task':c['id'],'kind':'retrieval_retry_without_verified_claims'})
                except (ValueError,TypeError,KeyError,RuntimeError) as e:changes.append({'task':c.get('id'),'kind':'retrieval_retry_unavailable','reason':str(e)})
                break
        if original:r['c21_original_plan']=original[0]
        r['c21_changes']=changes
        r['latency_seconds']=time.perf_counter()-start
        return finalize(r)

def finalize(r):
    parts=r.get('components',[])
    if not parts:return r
    notes=[]
    for c in parts:
        note=coverage_note(c)
        if note:notes.append(note);c['status']='partial'
    statuses=[c.get('status') for c in parts]
    if all(x in ('supported','verified_calculation') for x in statuses):r['status']='supported'
    elif any(x in ('supported','verified_calculation','partial') for x in statuses):r['status']='partial'
    else:r['status']='insufficient'
    summaries,comparisons=synthesis(parts)
    prefix=[]
    if summaries:prefix.append('Lectura de los datos observados\n'+'\n'.join(summaries))
    if notes:prefix.append('\n'.join(dict.fromkeys(notes)))
    if prefix:r['answer']='\n\n'.join(prefix+[r.get('answer','')])
    r['comparisons']=comparisons
    return r
