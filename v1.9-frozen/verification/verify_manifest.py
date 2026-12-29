import hashlib,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; committed=ROOT/'CLAIM_MANIFEST.json'
if __name__=='__main__':
 if not committed.exists():sys.exit('[FAIL] CLAIM_MANIFEST.json missing')
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'manifest.json';r=subprocess.run([sys.executable,str(ROOT/'src/build_claim_manifest.py'),'--output',str(p)],cwd=ROOT,capture_output=True,text=True)
  if r.returncode:print(r.stdout,r.stderr);sys.exit(r.returncode)
  assert hashlib.sha256(committed.read_bytes()).digest()==hashlib.sha256(p.read_bytes()).digest(),'Manifest byte mismatch'
 print('[PASS] Manifest deterministic regeneration gate passed.')
