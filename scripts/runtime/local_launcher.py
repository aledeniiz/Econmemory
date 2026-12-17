"""Repair/bootstrap for an existing EconMemory C20-UAX Windows installation.
Does not change the frozen engine, corpus, or original runner on disk.
"""
import os, sys, json, math, re, threading, time, uuid, hashlib, webbrowser
from pathlib import Path
from urllib import request, error, parse
from http.server import HTTPServer
from datetime import datetime
import econmemory.session as session_module
import local_server

ROOT=Path.cwd()
STATE=ROOT/'local_history'/'session.json'
TRANSPORT=session_module.transport
FROZEN_MODEL=TRANSPORT.MODEL
ORIGINAL_REQUEST=TRANSPORT.request_one
BAD={'error','uncertain','incomplete','running'}
API='https://api.openai.com/v1/'
TK=None

def clean_error(value,key):
    s=str(value or '')
    if key: s=s.replace(key,'[clave oculta]')
    s=re.sub(r'sk-[A-Za-z0-9_*-]{4,}', '[clave oculta]',s)
    return ' '.join(s.split())[:600]

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl): return None

class ApiResponse:
    def __init__(self,status,body): self.status_code=status; self.body=body
    def json(self): return json.loads(self.body)

def send_api(url,headers,body=None,timeout=120):
    if not url.startswith(API): raise ValueError('Destino API no autorizado')
    data=json.dumps(body,ensure_ascii=False).encode('utf-8') if body is not None else None
    req=request.Request(url,data=data,headers=headers,method='POST' if data is not None else 'GET')
    try:
        with request.build_opener(NoRedirect()).open(req,timeout=timeout) as response:
            return ApiResponse(response.status,response.read())
    except error.HTTPError as ex:
        return ApiResponse(ex.code,ex.read(65536))

def api_error(response,key):
    try:
        obj=response.json().get('error',{})
        return clean_error(' | '.join(str(obj.get(k) or '') for k in ('code','param','message') if obj.get(k)),key)
    except Exception: return ''

def compatible_request(row,key,compat=False):
    captured={}
    def post(url,*,headers,json,timeout,allow_redirects=False):
        body=dict(json)
        if compat:
            # Only for a known API compatibility rejection or explicitly chosen alternate model.
            body.pop('reasoning',None)
            body.pop('service_tier',None)
        r=send_api(url,headers,body,timeout[1])
        if r.status_code!=200:
            captured['detail']=api_error(r,key)
            captured['status']=r.status_code
        return r
    r=ORIGINAL_REQUEST(row,key,post=post)
    if r['status']!='completed' and captured.get('detail'):
        r['result']['error']='HTTP '+str(captured['status'])+': '+captured['detail']
    return r

def old_state():
    if not STATE.exists(): return None
    try:
        d=json.loads(STATE.read_text(encoding='utf-8'))
        return d if isinstance(d,dict) and d.get('version')=='C20' else None
    except Exception: return None

def needs_archive(previous,model,compat):
    return STATE.exists() and (previous is None or previous.get('model')!=model
      or bool(previous.get('api_compatibility'))!=bool(compat)
      or any(x.get('status') in BAD for x in previous.get('calls',[])))

def last_failure(d):
    if not d:return ''
    for r in reversed(d.get('calls',[])):
        if r.get('status') in BAD:
            return clean_error((r.get('result') or {}).get('error',r['status']),None)
    return ''

def archive():
    folder=STATE.parent/'archivos_anteriores'
    folder.mkdir(parents=True,exist_ok=True)
    name=folder/('session_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6]+'.json')
    STATE.replace(name)
    print('Historial original conservado en:',name,flush=True)
    return name

def model_list(key):
    try:
        r=send_api(API+'models',{'Authorization':'Bearer '+key},timeout=30)
        if r.status_code!=200:return []
        excluded=('audio','image','realtime','transcribe','tts','embedding','moderation','search')
        models=sorted({x['id'] for x in r.json().get('data',[]) if isinstance(x.get('id'),str) and x['id'].startswith('gpt-') and not any(y in x['id'] for y in excluded)})
        return models[:100]
    except Exception:return []

def gui_setup():
    global TK
    try:
        import tkinter as tk
        root=tk.Tk();root.withdraw();TK=root
    except Exception:TK=None

def alert(title,message):
    print(title+': '+message,flush=True)
    if TK:
        from tkinter import messagebox
        messagebox.showerror(title,message,parent=TK)

def confirm(title,message):
    if TK:
        from tkinter import messagebox
        return messagebox.askyesno(title,message,parent=TK)
    return input(message+' [s/N]: ').lower().strip()=='s'

def credentials(previous,model,budget='0.50',key='',detail='',models=None):
    if not TK:
        import getpass
        print('Pega la clave y pulsa Enter (la entrada no se muestra).')
        k=getpass.getpass('Clave OpenAI: ').strip()
        if not k:return None
        m=input('Modelo ['+model+']: ').strip() if models else ''
        b=input('Limite estimado USD ['+str(budget)+']: ').strip() or str(budget)
        return k,m or model,b
    import tkinter as tk
    from tkinter import ttk
    top=tk.Toplevel(TK)
    top.title('EconMemory | Conexion y reparacion')
    top.geometry('590x'+('510' if detail else '430'));top.minsize(510,400)
    top.configure(bg='#eef4ef')
    frame=ttk.Frame(top,padding=22);frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='EconMemory C20-UAX',font=('Segoe UI',20,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Conexion real con OpenAI. Sin alojamiento.',font=('Segoe UI',10)).pack(anchor='w',pady=(0,12))
    if detail:ttk.Label(frame,text=detail,wraplength=535,foreground='#993b27').pack(anchor='w',pady=(0,10))
    ttk.Label(frame,text='Clave API OpenAI (pega con Ctrl+V)').pack(anchor='w')
    k=tk.StringVar(value=key);ent=ttk.Entry(frame,textvariable=k,show='•',font=('Segoe UI',11));ent.pack(fill='x',pady=(3,5))
    show=tk.BooleanVar()
    ttk.Checkbutton(frame,text='Mostrar clave',variable=show,command=lambda:ent.configure(show='' if show.get() else '•')).pack(anchor='w')
    ttk.Label(frame,text='Modelo unico').pack(anchor='w',pady=(12,0))
    m=tk.StringVar(value=model)
    if models:
        ttk.Combobox(frame,textvariable=m,values=models,state='normal').pack(fill='x',pady=(3,5))
    else:ttk.Entry(frame,textvariable=m,state='readonly').pack(fill='x',pady=(3,5))
    ttk.Label(frame,text='Limite acumulado estimado USD (0,01 - 5)').pack(anchor='w',pady=(10,0))
    b=tk.StringVar(value=str(budget));ttk.Entry(frame,textvariable=b).pack(fill='x',pady=(3,5))
    ttk.Label(frame,text='Una comprobacion real muy breve antes de abrir. La clave no se guarda. Si hay un registro bloqueado, se archiva y comienza una sesion nueva. El limite es una estimacion, no una garantia de facturacion.',wraplength=535).pack(anchor='w',pady=(10,10))
    answer=[]
    def submit():
        answer.extend([k.get().strip(),m.get().strip(),b.get().strip()]);top.destroy()
    ttk.Button(frame,text='Conectar y reparar',command=submit).pack(anchor='e')
    top.bind('<Return>',lambda e:submit())
    top.protocol('WM_DELETE_WINDOW',top.destroy)
    ent.focus_set();top.lift();top.attributes('-topmost',True);top.after(500,lambda:top.attributes('-topmost',False));TK.wait_window(top)
    return tuple(answer) if answer else None

def probe_row(model,seq):
    prompt='Responde solo con la palabra OK.'
    case=str(uuid.uuid4())
    return TRANSPORT.make_row(dict(seq=seq,case_id=case,arm='diagnostic',question='Comprobacion de conexion',prompt=prompt,prompt_hash=hashlib.sha256((model+'diagnostic'+case+prompt).encode()).hexdigest(),effort='none',max_output=128))

def main():
    gui_setup()
    try:
        server=HTTPServer(('127.0.0.1',8765),local_server.LocalHandler)
    except OSError:
        alert('Cierra el EconMemory anterior','Hay otro servidor usando el puerto 8765. Cierra la ventana de comandos anterior y vuelve a abrir esta reparacion.')
        return 2
    with server:
        previous=old_state()
        prior=last_failure(previous)
        if prior:print('Fallo previo registrado:',prior,flush=True)
        detail=('Fallo anterior: '+prior) if prior else ''
        model=(previous or {}).get('model',FROZEN_MODEL)
        budget=str((previous or {}).get('budget_usd') or 0.50)
        key=''; choices=None
        compat=bool((previous or {}).get('api_compatibility',False))
        acknowledged=False
        while True:
            entered=credentials(previous,model,budget,key,detail,choices)
            if entered is None:return 0
            key,chosen,budget=entered
            try:
                limit=float(budget.replace(',','.'))
                if not math.isfinite(limit) or not .01<=limit<=5:raise ValueError()
                if not key or any(c.isspace() for c in key):raise ValueError('Clave vacia o con espacios internos.')
                if not chosen or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}',chosen):raise ValueError('Identificador de modelo invalido.')
            except ValueError as ex:
                detail=str(ex) or 'Introduce un limite entre 0,01 y 5 USD.'
                continue
            if chosen!=model:compat=(chosen!=FROZEN_MODEL);acknowledged=False
            model=chosen
            if model!=FROZEN_MODEL and not acknowledged:
                if not confirm('Cambio de modelo opcional','El modelo congelado era '+FROZEN_MODEL+'. Usar '+model+' conserva un unico LLM y el corpus, pero cambia el modelo y las metricas ya no son comparables. Los costes heredados tampoco son fiables. ¿Aceptas?'):
                    model=FROZEN_MODEL;compat=False;choices=None;continue
                acknowledged=True
            TRANSPORT.MODEL=model;session_module.MODEL=model
            reset=needs_archive(previous,model,compat)
            oldcalls=[] if reset or not previous else previous.get('calls',[])
            row=probe_row(model,len(oldcalls))
            if (TRANSPORT.spent_reserved(oldcalls)+row['reserveUnits'])*TRANSPORT.UNIT_USD>limit:
                detail='El limite es insuficiente para la comprobacion y el gasto acumulado anterior. Aumentalo si quieres continuar.'
                continue
            print('Comprobando API con el modelo',model,'...',flush=True)
            result=compatible_request(row,key,compat)
            row.update(result)
            if row['status']=='completed':break
            message=clean_error((row.get('result') or {}).get('error','Respuesta no completada'),key)
            print('Fallo real de API:',message,flush=True)
            if row['status'] in {'uncertain','incomplete'}:
                alert('No se puede confirmar la llamada',message+'\nNo se reintenta: podria haberse facturado. Revisa la conectividad o el saldo antes de abrir de nuevo.')
                return 3
            # A confirmed HTTP rejection is not automatically repeated.
            if 'HTTP 400' in message and not compat and any(x in message.lower() for x in ('reasoning','service_tier')):
                if confirm('Parametro API incompatible',message+'\n¿Probar el mismo modelo sin los parametros opcionales reasoning/service_tier? El motor y el corpus siguen intactos.'):
                    compat=True;detail='Reintento autorizado en modo de compatibilidad. Confirma la conexion.';continue
            if any(x in message.lower() for x in ('model_not_found','does not exist','not have access','http 404','http 403')):
                models=model_list(key)
                if models and confirm('El modelo no esta disponible',message+'\n¿Quieres ver los modelos de texto que esta clave tiene disponibles y elegir uno? No se cambiara sin tu permiso.'):
                    choices=[FROZEN_MODEL]+[m for m in models if m!=FROZEN_MODEL]
                    detail=message;continue
            detail=message
            if 'HTTP 401' in message:detail+=' | Comprueba que has pegado la clave API y no otra credencial.'
            if 'HTTP 429' in message:detail+=' | Comprueba el saldo o limite de tu cuenta API. El saldo de ChatGPT no es saldo API.'
            alert('La API no permite iniciar',detail)
            # Let the user correct their key without calling the API again automatically.
            continue
        if reset:
            archive()
        TRANSPORT.request_one=lambda r,k:compatible_request(r,k,compat)
        s=session_module.Session(STATE,key,limit)
        s.state['api_compatibility']=compat
        if model!=FROZEN_MODEL:s.state['pricing_basis']='Approximate inherited C16 pricing; not valid for alternate model.'
        if reset and previous and previous.get('model')==model:
            # Keep prior turns visible in a separate archived conversation namespace.
            for old in previous.get('answers',[]):
                copy=dict(old);copy['conversation']='archivo-'+str(old.get('conversation','principal'))[:50];s.state['answers'].append(copy)
        s.state['calls'].append(row);s.save()
        server.session=s
        key=None
        if TK:TK.destroy()
        url='http://127.0.0.1:8765/'
        print('API verificada. Modelo:',model,flush=True)
        print('Abriendo',url,'| Cierra esta ventana para detener EconMemory.',flush=True)
        threading.Timer(.3,lambda:webbrowser.open(url)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        # Never print a traceback that might contain credentials or request contents.
        alert('Error local',clean_error(str(exc),None))
        sys.exit(1)
