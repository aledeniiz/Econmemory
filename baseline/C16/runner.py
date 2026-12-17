import os, json, time, hashlib, base64, gzip, getpass, math
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request, urllib.error
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
class _Response:
    def __init__(self,status,body):self.status_code=status;self._body=body
    def json(self):return json.loads(self._body)
def http_post(url, *, headers, json, timeout, allow_redirects=False):
    import json as _json
    req=urllib.request.Request(url,data=_json.dumps(json,ensure_ascii=False).encode(),headers=headers,method='POST')
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req,timeout=timeout[1]) as resp:
            return _Response(resp.status,resp.read())
    except urllib.error.HTTPError as e:
        return _Response(e.code,b'')

MODEL = 'gpt-6-luna'
BUDGET_USD = 0.50
UNIT_USD = 1e-8
PRICE = {'input':0.10, 'cached':0.01, 'output':0.50, 'cache_write_upper':0.25}
BUDGET = int(BUDGET_USD / UNIT_USD)
WORKERS = 4
OUT = Path('EconMemory_C13_Luna_Raw.json')
EXPECTED_SHA = 'a574196b391922935719c8138627e879682f30d7bd93598470f58decc1e59087'

def utc():
    return datetime.now(timezone.utc).isoformat()

def check_manifest(raw):
    assert hashlib.sha256(raw).hexdigest()==EXPECTED_SHA, 'Manifiesto no coincide con C13 congelado.'
    m=json.loads(raw)
    assert len(m)==322 and [x['seq'] for x in m]==list(range(322))
    for x in m:
        assert hashlib.sha256(x['prompt'].encode()).hexdigest()==x['prompt_hash']
        assert x['effort']=='none' and 1<=x['max_output']<=500
    return m

def reserve(x):
    # Upper estimate: UTF-8 bytes + 2048 overhead, no cached-input discount;
    # all input conservatively priced as possible 12h cache writes; cap output.
    return (len(x['prompt'].encode())+2048)*25 + int(x['max_output'])*50

def make_row(x):
    return {'seq':x['seq'],'caseId':x['case_id'],'arm':x['arm'],'question':x['question'],
            'prompt':x['prompt'],'promptHash':x['prompt_hash'],'effort':x['effort'],
            'maxOutput':x['max_output'],'status':'pending','reserveUnits':reserve(x),
            'actualUnits':None,'result':None,'startedAt':None,'finishedAt':None}

def load_state(m):
    if not OUT.exists():return [make_row(x) for x in m]
    data=json.loads(OUT.read_text())
    assert data.get('manifest_sha256')==EXPECTED_SHA and data.get('model')==MODEL, 'Checkpoint incompatible'
    rows=data['rows']
    assert len(rows)==len(m)
    for x,d in zip(m,rows):
        base=make_row(x)
        assert all(d[k]==v for k,v in base.items() if k not in ('status','actualUnits','result','startedAt','finishedAt')), 'Checkpoint modificado'
        assert d['status'] in {'pending','running','completed','incomplete','error','uncertain'}
        if d['status']=='running':
            d['status']='uncertain'
            d['result']={'error':'Interrupción: petición posiblemente facturada. No se repite automáticamente.', 'status':'uncertain'}
    return rows

def spent_reserved(rows):
    return sum(max(0,int(r['actualUnits'])) if r['actualUnits'] is not None else r['reserveUnits']
               for r in rows if r['status']!='pending')

def save(rows):
    data={'model':MODEL,'pricePerMillion':PRICE,'unitUsd':UNIT_USD,'manifest_sha256':EXPECTED_SHA,
          'budgetUsd':BUDGET_USD,'count':len(rows),'done':sum(r['status'] not in ('pending','running') for r in rows),
          'completed':sum(r['status']=='completed' for r in rows),'errors':sum(r['status'] in ('error','uncertain','incomplete') for r in rows),
          'reservedOrMeasuredUsd':spent_reserved(rows)*UNIT_USD,'actualMeasuredUsd':sum(r['actualUnits'] or 0 for r in rows)*UNIT_USD,
          'lastUpdatedAt':utc(),'rows':rows}
    tmp=OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2));tmp.replace(OUT)

def request_one(row,key,post=http_post):
    start=time.monotonic()
    def fail(status,err,actual=None):
        return {'status':status,'actualUnits':actual,'result':{'error':err,'model':MODEL,'status':status,'seconds':round(time.monotonic()-start,3)},
                'finishedAt':utc()}
    try:
        # No tool calls, no redirects, no retry. Send credential only to official API.
        p=post('https://api.openai.com/v1/responses',
               headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},
               json={'model':MODEL,'input':row['prompt'],'reasoning':{'effort':row['effort']},
                     'max_output_tokens':row['maxOutput'],'store':False,'service_tier':'default'},
               timeout=(15,120),allow_redirects=False)
    except (OSError, TimeoutError, urllib.error.URLError):
        return fail('uncertain','Interrupción de red/timeout: puede existir un cargo. No se reintenta.')
    if p.status_code!=200:
        # Never log the full request, raw error message, headers or credential.
        return fail('error',f'HTTP {p.status_code}. Se detiene el lote; revisa clave, saldo, modelo o rate limit.')
    try:
        d=p.json(); u=d['usage']; it=int(u['input_tokens']); ot=int(u['output_tokens'])
        details=u.get('input_tokens_details') or {}; cached=int(details.get('cached_tokens') or 0)
        writes=int(details.get('cache_write_tokens') or 0)
        assert 0<=cached<=it and 0<=writes<=it and ot>=0
        # Conservatively count all cache-write tokens at the upper available tariff,
        # without assuming a discount if the categories overlap.
        units=(it-cached)*10+cached+ot*50+writes*25
        answer='\n'.join(c.get('text','') for x in d.get('output',[]) if x.get('type')=='message'
                           for c in x.get('content',[]) if c.get('type')=='output_text')
        status=d.get('status','unknown'); model=d.get('model','')
        actual_status='completed' if status=='completed' and answer.strip() and model.startswith(MODEL) else 'incomplete'
        if units>row['reserveUnits']:actual_status='uncertain'
        result={'error':None if actual_status=='completed' else 'Respuesta incompleta, vacía, modelo distinto o reserva superada.',
                'model':model,'usage':{'inputTokens':it,'cachedTokens':cached,'cacheWriteTokens':writes,'outputTokens':ot,
                'reasoningTokens':int((u.get('output_tokens_details') or {}).get('reasoning_tokens') or 0)},
                'answer':answer,'reason':(d.get('incomplete_details') or {}).get('reason'),
                'status':status,'seconds':round(time.monotonic()-start,3),'responseId':d.get('id')}
        return {'status':actual_status,'actualUnits':units,'result':result,'finishedAt':utc()}
    except (ValueError,TypeError,KeyError,AttributeError,AssertionError):
        return fail('uncertain','Respuesta API no interpretable; posible cargo conservador reservado.')

def run(m,key,post=http_post,workers=WORKERS):
    rows=load_state(m);save(rows)
    pending=[r for r in rows if r['status']=='pending']
    if not pending:
        print('No hay llamadas nuevas pendientes; exportando resultados existentes.');return rows
    print(f'Pendientes: {len(pending)}. Reserva restante estimada: ${sum(r["reserveUnits"] for r in pending)*UNIT_USD:.4f}.')
    # First call of a new/resumed session is a single real pilot, drawn from the manifest, not extra.
    idx=0;limit=1
    while idx<len(pending):
        batch=pending[idx:idx+limit]
        if spent_reserved(rows)+sum(r['reserveUnits'] for r in batch)>BUDGET:
            print('Protección presupuestaria: no se lanzan más llamadas.');break
        for r in batch:r['status']='running';r['startedAt']=utc()
        save(rows) # Mark inflight before dispatch so interruption is not retried blindly.
        try:
            with ThreadPoolExecutor(max_workers=limit) as pool:
                fut={pool.submit(request_one,r,key,post):r for r in batch}
                for f in as_completed(fut):
                    r=fut[f];r.update(f.result());save(rows)
        except KeyboardInterrupt:
            print('Interrumpido. Las peticiones que quedaron en curso no se repetirán automáticamente.')
            save(rows);break
        idx+=len(batch);limit=min(workers,4)
        completed=sum(r['status']=='completed'for r in rows)
        print(f'{completed}/{len(rows)} completas | coste medido ${sum(r["actualUnits"] or 0 for r in rows)*UNIT_USD:.5f} | reserva/control ${spent_reserved(rows)*UNIT_USD:.5f}',flush=True)
        if any(r['status'] in ('uncertain','error') for r in batch):
            print('Lote detenido por error o respuesta incierta. Exporta el checkpoint; no se reintenta automáticamente.')
            break
        if idx==1 and batch[0]['status']!='completed':
            print('La llamada de comprobación no produjo una respuesta completa.'); break
    save(rows);return rows
