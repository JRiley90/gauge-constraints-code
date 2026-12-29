from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from canonical_graphs import NUM_VERTICES,EDGES,CYCLE_BASES
def connected(V,edges):
 a=[[] for _ in range(V)]
 for u,v in edges:a[u].append(v);a[v].append(u)
 seen={0}; stack=[0]
 while stack:
  u=stack.pop()
  for v in a[u]:
   if v not in seen:seen.add(v);stack.append(v)
 return len(seen)==V
def simple(edges):
 s=set()
 for u,v in edges:
  if u==v or tuple(sorted((u,v))) in s:return False
  s.add(tuple(sorted((u,v))))
 return True
def simple_cycle(c,edges):
 if len(c)<3 or len(set(c))!=len(c) or any(i<0 or i>=len(edges) for i in c):return False
 a={}
 for i in c:
  u,v=edges[i];a.setdefault(u,[]).append(v);a.setdefault(v,[]).append(u)
 if any(len(x)!=2 for x in a.values()):return False
 seen={next(iter(a))}; stack=list(seen)
 while stack:
  u=stack.pop()
  for v in a[u]:
   if v not in seen:seen.add(v);stack.append(v)
 return len(seen)==len(a)
if __name__=='__main__':
 for n,V in NUM_VERTICES.items():
  assert connected(V,EDGES[n]); assert simple(EDGES[n]); assert all(simple_cycle(c,EDGES[n]) for c in CYCLE_BASES[n]); print(f'[PASS] Graph {n} verified.')
