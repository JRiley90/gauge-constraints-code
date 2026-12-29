import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from canonical_graphs import get_mask_spectrum
if __name__=='__main__':
 masks,counts=get_mask_spectrum('T10')
 assert list(masks)==[1,2,3,4,6,8,12,16,24,32,48]
 assert list(counts)==[2,1,1,1,1,1,1,2,1,3,1]
 assert int(np.sum(counts))==15;print('[PASS] T10 mask multiset verified.')
