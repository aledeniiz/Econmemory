"""Candidate retrieval for C14. No reference labels or expected answers used here."""
import collections,json,re,sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'baseline/C10_1'))
from econ101.lexicon import toks,projection
class Retriever:
 def __init__(self):
  self.chunks=[json.loads(l) for l in (ROOT/'baseline/C10_1/data/chunks.jsonl').open()]
  self.ids=[x['id'] for x in self.chunks];self.byid={x['id']:x for x in self.chunks}
  self.index={k:j for j,k in enumerate(self.ids)}
  self.cv=CountVectorizer(analyzer=toks,dtype=np.float32);M=self.cv.fit_transform([x['text']+' '+x['title']+' '+(x['heading'] or '') for x in self.chunks])
  lens=np.asarray(M.sum(axis=1)).ravel();df=np.asarray((M>0).sum(axis=0)).ravel();idf=np.log1p((len(self.ids)-df+.5)/(df+.5));W=M.tocoo()
  W.data=W.data*2.2/(W.data+1.2*(.25+.75*lens[W.row]/lens.mean()))*idf[W.col];self.W=W.tocsr()
  self.groups=collections.defaultdict(list)
  for x in self.chunks:self.groups[x['source']].append(x['id'])
  self.gpos={k:i for group in self.groups.values() for i,k in enumerate(group)}
  self.title_vocab=CountVectorizer(analyzer=toks,dtype=np.float32)
  T=self.title_vocab.fit_transform([x['title']+' '+(x['heading'] or '') for x in self.chunks])
  df=np.asarray((T>0).sum(axis=0)).ravel();idf=np.log1p((len(self.ids)-df+.5)/(df+.5));self.T=T.multiply(idf).tocsr()
 def rank(self,q,translation,needs):
  # Preserve bilingual retrieval; independent title/heading signal and glossary projection.
  queries=list(dict.fromkeys([s for s in [q,translation,projection(q),*needs] if s and s.strip()]))
  ranks=[]
  for t in queries:
   scores=(self.W@self.cv.transform([t]).T).toarray().ravel()
   ranks.append([self.ids[i] for i in np.argsort(-scores,kind='stable')[:60] if scores[i]>0])
  rrf=collections.Counter()
  for a in ranks:
   for j,k in enumerate(a):rrf[k]+=1/(61+j)
  tt=(self.T@self.title_vocab.transform([q+' '+translation]).T).toarray().ravel()
  for j,i in enumerate(np.argsort(-tt,kind='stable')[:30]):
   if tt[i]>0:rrf[self.ids[i]]+=.35/(61+j)
  return [k for k,_ in rrf.most_common(100)]
 def packet(self,rank,budget=4000,cap=20,neighbors=True):
  # Keep a diversity of documents and take adjacent passages for truncated contexts.
  out=[];parents=set();count=collections.Counter();cost=0
  def add(k):
   nonlocal cost
   x=self.byid[k];c=(len(x['text'])+2)//3+40
   if k in out or x['parent_id'] in parents or c+cost>budget or len(out)>=cap:return False
   parents.add(x['parent_id']);out.append(k);cost+=c;count[x['source']]+=1;return True
  # First half of budget: ranked evidence, at most two per source in that pass.
  for k in rank:
   if cost>budget*.55:break
   if count[self.byid[k]['source']]<2:add(k)
  if neighbors:
   for k in out[:5]:
    x=self.byid[k];group=self.groups[x['source']];p=self.gpos[k]
    for j in (p-1,p+1):
     if cost>budget*.80:break
     if 0<=j<len(group):add(group[j])
  for k in rank:add(k)
  return out
