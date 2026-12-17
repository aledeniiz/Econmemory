from uax import LocalSession,MISSING
from tempfile import TemporaryDirectory
from pathlib import Path
def test_indicadores():
 with TemporaryDirectory() as folder:
  session=LocalSession(Path(folder)/'s.json')
  for q,n in [('¿Cuál es el PIB de España?',1),('¿Cómo evolucionó el desempleo en España entre 2008 y 2015?',8),('¿Cómo evolucionó el PIB real por habitante de España frente al de la zona euro entre 2000 y 2023?',48),('¿Cómo evolucionó el crecimiento del PIB real mundial entre 2019 y 2023 y cómo se comparó con el de Europa y Asia?',15),('Compara el crecimiento del PIB real del mundo, Europa y Asia entre 2019 y 2023',15),('Inflación de Alemania en 2019',1)]:
   r=session.ask(q)
   assert r['components'],q
   assert len(r['components'][0]['rows'])==n and 'https://' in r['answer'],q
   if n in (15,48):assert MISSING in r['answer']
  assert not session.state['calls']
if __name__=='__main__':test_indicadores();print('6 casos correctos')
