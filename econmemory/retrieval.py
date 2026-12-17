"""Local BM25, bilingual projection, optional experimental LSA and coverage packing."""
from pathlib import Path
import json,re,collections,unicodedata,itertools
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer,TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
R=Path(__file__).resolve().parents[1]
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def tokens(s):return re.findall(r'(?u)\b\w\w+\b',norm(s))
LEX={'crisis':'crisis','desempleo':'unemployment','causas':'causes','consecuencias':'consequences','politica monetaria':'monetary policy','politica fiscal':'fiscal policy','patron oro':'gold standard','inflacion':'inflation','deuda':'debt','petroleo':'oil','crecimiento':'growth','depresion':'depression','bancos':'banks','bancaria':'banking','guerra':'war','comercio':'trade','reconstruccion':'reconstruction','reparaciones':'reparations','hiperinflacion':'hyperinflation','tipos de interes':'interest rates','rescate':'bailout','diferencias':'differences','integracion':'integration','balanza':'balance','cambio':'exchange','pobreza':'poverty','china':'china','japon':'japan','alemania':'germany','espana':'spain','estados unidos':'united states','latinoamerica':'latin america','asiatica':'asian','burbuja':'bubble','liquidez':'liquidity','contagio':'contagion','convertibilidad':'convertibility'}
def expand(q):return q+' '+' '.join(v for k,v in LEX.items() if k in norm(q))
class Retriever:
 def __init__(self,semantic=False,rerank=True,aliases=False,include_new=False,supplement=True):
  self.chunks=[json.loads(l) for l in (R/'data/chunks.jsonl').open()];self.chunks=[x for x in self.chunks if include_new or not x['id'].startswith('C18-')];self.supplement=supplement;self._extra=None;self.semantic=semantic;self.rerank=rerank;self.aliases=aliases
  texts=[x['title']+' '+str(x.get('heading') or '')+' '+x['text'] for x in self.chunks];self.cv=CountVectorizer(analyzer=tokens,dtype=np.float32);m=self.cv.fit_transform(texts);lens=np.asarray(m.sum(axis=1)).ravel();df=np.asarray((m>0).sum(axis=0)).ravel();idf=np.log1p((len(texts)-df+.5)/(df+.5));w=m.tocoo();w.data=w.data*2.2/(w.data+1.2*(.25+.75*lens[w.row]/max(lens.mean(),1)))*idf[w.col];self.w=w.tocsr();self.idf=idf
  if semantic:
   self.tfidf=TfidfVectorizer(analyzer=tokens,max_features=40000,dtype=np.float32);m=self.tfidf.fit_transform(texts);self.svd=TruncatedSVD(n_components=96,random_state=17);self.vectors=normalize(self.svd.fit_transform(m))
 @staticmethod
 def compatible(x,years):
  if not years:return True
  a,b=x.get('event_start'),x.get('event_end')
  if a is not None and b is not None:return any(a<=y<=b for y in years)
  ys=x.get('event_years',[]);return not ys or any(abs(y-z)<=1 for y in ys for z in years)
 def split_aliases(self,q):
  # OCR/compound variants only when the joined token is absent but both parts exist.
  vocab=self.cv.vocabulary_;out=[]
  for term in set(tokens(q)):
   if len(term)<9 or term in vocab:continue
   candidates=[]
   for pos in range(3,len(term)-2):
    a,b=term[:pos],term[pos:]
    if a in vocab and b in vocab and max(self.idf[vocab[a]],self.idf[vocab[b]])>=5.5:
     candidates.append((float(self.idf[vocab[a]]+self.idf[vocab[b]]),a,b))
   if candidates:
    _,a,b=max(candidates);out.append(a+' '+b)
  return out[:2]
 def rank(self,q,years=(),variants=(),temporal=True):
  rrf=collections.Counter();best={}
  for query in dict.fromkeys([q,expand(q),*variants,*(self.split_aliases(q) if self.aliases else [])]):
   score=(self.w@self.cv.transform([query]).T).toarray().ravel()
   for pos,i in enumerate(np.argsort(-score,kind='stable')[:150]):
    if score[i]<=0 or temporal and not self.compatible(self.chunks[i],years):continue
    rrf[i]+=1/(60+pos);best[i]=max(best.get(i,0),float(score[i]))
   if self.semantic:
    v=normalize(self.svd.transform(self.tfidf.transform([query])));sc=(self.vectors@v.T).ravel()
    for pos,i in enumerate(np.argsort(-sc,kind='stable')[:100]):
     if sc[i]<.08 or temporal and not self.compatible(self.chunks[i],years):continue
     rrf[i]+=.45/(60+pos)
  ranked=rrf.most_common(100)
  if self.rerank:ranked=sorted(ranked,key=lambda p:p[1]+(.012 if years and self.chunks[p[0]].get('event_start') is not None and self.compatible(self.chunks[p[0]],years) else 0),reverse=True)
  return [dict(self.chunks[i],retrieval_score=float(v),lexical_score=best.get(i,0)) for i,v in ranked]
 def packet(self,needs,budget=24000,coverage=True,temporal=True):
  ranks=[self.rank(n['query'],n.get('years',[]),n.get('variants',[]),temporal) for n in needs];chosen=[];seen=set();counts=collections.Counter();cost=0
  queues=itertools.zip_longest(*[r[:30] for r in ranks]) if coverage else [ranks[0] if ranks else []]
  for group in queues:
   for x in group:
    if x is None or x['id'] in seen or counts[x['source']]>=4:continue
    ts=set(tokens(x['text']))
    if any(len(ts&ys)/max(1,len(ts|ys))>.85 for ys in [set(tokens(z['text'])) for z in chosen]):continue
    row=dict(x,ref='E'+str(len(chosen)+1).zfill(3));size=len(json.dumps(row,ensure_ascii=False).encode())
    if cost+size>budget:continue
    chosen.append(row);seen.add(x['id']);counts[x['source']]+=1;cost+=size
  # Keep the C17 packet byte-for-byte; supplemental candidates cannot evict useful evidence.
  previous_cost=cost;added=[]
  if self.supplement and not self.semantic and coverage:
   if self._extra is None:self._extra=Retriever(semantic=False,rerank=self.rerank,aliases=True,include_new=True,supplement=False)
   extra=self._extra.packet(needs,budget=budget,coverage=coverage,temporal=temporal)
   rare=[a.split() for n in needs for a in self._extra.split_aliases(n['query'])]
   for x in extra['evidence'][:12]:
    if len(added)>=2:break
    if x['id'] in seen:continue
    is_new=x['id'].startswith('C18-');words=set(tokens(x['text']))
    is_anchor=any(set(parts)<=words for parts in rare)
    if not is_new and not is_anchor:continue
    row=dict(x,ref='E'+str(len(chosen)+1).zfill(3));size=len(json.dumps(row,ensure_ascii=False).encode())
    if cost+size>budget+5000:continue
    chosen.append(row);seen.add(x['id']);cost+=size;added.append(row['id'])
  # C19: source-local body-only second look, keeping every existing fragment.
  # The title can dominate BM25 and a source cap can exclude the answer paragraph.
  mechanism_ids=[]
  if self.supplement and not self.semantic and coverage and chosen:
   focus={x['source'] for x in chosen if x.get('event_start') is not None}
   if focus:
    queries=[set(tokens(n['query']+' '+' '.join(n.get('variants',[])))) for n in needs]
    bigrams=[set(zip(tokens(n['query']),tokens(n['query'])[1:])) for n in needs]
    stop=set('the of and in to for a an by on at with from as is was were it how what which que los las del una para con por como cual'.split())
    vocabulary=self.cv.vocabulary_
    def body_score(x):
     bt=tokens(x['text']);body=collections.Counter(bt);bp=set(zip(bt,bt[1:]));best=0
     for terms,phrases in zip(queries,bigrams):
      terms=terms-stop-set(tokens(x['title']))
      score=sum(float(self.idf[vocabulary[t]])*min(body[t],2) for t in terms if t in vocabulary and not t.isdigit())
      phrase_score=sum(float(self.idf[vocabulary[a]]+self.idf[vocabulary[b]]) for a,b in phrases&bp if a in vocabulary and b in vocabulary and a not in stop and b not in stop and not a.isdigit() and not b.isdigit())
      best=max(best,score+3*phrase_score)
     return best
    # Only compatible existing sources with a body match, no external lookup.
    candidates=[x for x in self.chunks if x['source'] in focus and x['id'] not in seen and any(self.compatible(x,n.get('years',[])) for n in needs)]
    for x in sorted(candidates,key=body_score,reverse=True):
     if len(mechanism_ids)>=1:break
     if body_score(x)<8:break
     ts=set(tokens(x['text']))
     if any(len(ts&set(tokens(z['text'])))/max(1,len(ts|set(tokens(z['text']))))>.85 for z in chosen):continue
     row=dict(x,ref='E'+str(len(chosen)+1).zfill(3),retrieval_score=0,lexical_score=body_score(x))
     size=len(json.dumps(row,ensure_ascii=False).encode())
     if cost+size>budget+5000:continue
     chosen.append(row);seen.add(row['id']);cost+=size;mechanism_ids.append(row['id']);added.append(row['id'])
  return dict(evidence=chosen,used_bytes=cost,budget_bytes=budget+5000 if added else budget,base_bytes=previous_cost,supplemental_ids=added,mechanism_ids=mechanism_ids,need_candidates=[[x['id'] for x in r[:20]] for r in ranks],need_coverage=[sum(x['id'] in seen for x in r[:20]) for r in ranks])
