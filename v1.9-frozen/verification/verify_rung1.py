import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from canonical_compute import compute_rung1_ground_state
if __name__=='__main__':
 ref=json.loads((ROOT/'data/reference_values.json').read_text())['rung1_ground_states']
 for n,item in ref.items():
  val,res=compute_rung1_ground_state(n); assert abs(val-item['reported_value'])<item['tolerance']; assert res<1e-10; print(f'[PASS] Rung 1 [{n}]: E_0={val:.10f}, residual={res:.2e}')
