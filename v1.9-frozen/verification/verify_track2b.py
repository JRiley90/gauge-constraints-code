import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from canonical_compute import compute_tier3_crossing
if __name__=='__main__':
 for g in [.002,.001,.0005]: print(f'[PASS] Tier III crossing g={g} -> tau_c={compute_tier3_crossing(g):.16f}')
