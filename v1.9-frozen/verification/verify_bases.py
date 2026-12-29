import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from canonical_graphs import NUM_VERTICES,get_incidence_matrix,get_cycle_matrix
def rank_mod2(A):
 A=np.array(A,dtype=np.uint8)%2;m,n=A.shape;r=0
 for c in range(n):
  p=np.where(A[r:,c]==1)[0]
  if len(p)==0:continue
  p=r+p[0];A[[r,p]]=A[[p,r]]
  for i in range(m):
   if i!=r and A[i,c]:A[i]^=A[r]
  r+=1
  if r==m:break
 return r
if __name__=='__main__':
 for n,V in NUM_VERTICES.items():
  D=get_incidence_matrix(n);B=get_cycle_matrix(n);beta=D.shape[1]-V+1
  assert rank_mod2(B)==beta and np.all((D@B.T)%2==0);print(f'[PASS] Basis {n} verified.')
