import json,subprocess,sys,tempfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 m=json.loads((ROOT/'CLAIM_MANIFEST.json').read_text());t=json.loads((ROOT/'data/table1.json').read_text());mc={c['claim_id']:c for c in m['claims']}; expected={'CLM-007','CLM-008','CLM-009','CLM-012','CLM-013'}
 assert {r['claim_id'] for r in t['rows']}==expected
 for r in t['rows']:
  c=mc[r['claim_id']];assert r['g']==c['g'];assert r['canonical']==c['canonical_for_manuscript'];assert r['tau_c']==c['computed_value']
  if r['canonical']: assert r['historical_tau_c']==c['reference_value'] and abs(r['absolute_difference']-c['absolute_difference'])<1e-15
 print('[PASS] Manifest/table bidirectional consistency passed.')
 with tempfile.TemporaryDirectory() as td:
  tj=Path(td)/'table.json';tx=Path(td)/'table.tex';subprocess.run([sys.executable,str(ROOT/'generate_release_artifacts.py'),'--manifest',str(ROOT/'CLAIM_MANIFEST.json'),'--table-json',str(tj),'--table-tex',str(tx)],cwd=ROOT,check=True,capture_output=True)
  assert tj.read_bytes()==(ROOT/'data/table1.json').read_bytes();assert tx.read_bytes()==(ROOT/'manuscript/generated/table1.tex').read_bytes()
 print('[PASS] Generated table artifacts are byte-identical to committed artifacts.')
