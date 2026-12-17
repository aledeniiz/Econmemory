import argparse,os,getpass,json
from econmemory.session import Session
p=argparse.ArgumentParser();p.add_argument('--budget',type=float,default=0);p.add_argument('--session',default='c17_session.json');a=p.parse_args();s=Session(a.session,(os.getenv('OPENAI_API_KEY') or getpass.getpass('Clave OpenAI: ')) if a.budget else None,a.budget)
while True:
 try:q=input('EconMemory C17> ')
 except EOFError:break
 if q.lower() in ('exit','salir','quit'):break
 r=s.ask(q);print(r['answer']);print('Estado:',r['status'])
