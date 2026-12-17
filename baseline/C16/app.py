"""Interactive CLI, no paid requests unless --luna and --budget explicitly selected."""
import argparse,getpass
from session import Session,display
p=argparse.ArgumentParser(description='EconMemory C16')
p.add_argument('--luna',action='store_true',help='habilitar único LLM (costo)')
p.add_argument('--budget',type=float,default=0,help='tope local estimado acumulado; máximo 0,25 USD')
p.add_argument('--session',default='econmemory_c16_session.json')
p.add_argument('--question',help='una pregunta y salida')
if __name__=='__main__':
 a=p.parse_args()
 if (a.luna and a.budget<=0) or (not a.luna and a.budget!=0):p.error('Luna requiere --luna y presupuesto explícito > 0')
 key=getpass.getpass('Clave OpenAI (entrada oculta): ') if a.luna else None
 s=Session(a.session,key,a.budget)
 print('EconMemory C16 | '+('Luna habilitada con presupuesto estimado' if a.luna else 'solo local, cero API'))
 if a.question:display(s.ask(a.question))
 else:
  while True:
   try:q=input('\nPregunta (/fin, /exportar): ').strip()
   except (EOFError,KeyboardInterrupt):break
   if q=='/fin':break
   if q=='/exportar':print(s.export_excel_csv());continue
   if not q:continue
   try:display(s.ask(q))
   except ValueError as e:print(e)
