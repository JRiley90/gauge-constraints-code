import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 hf=ROOT/'SHA256SUMS'; assert hf.exists()
 for line in hf.read_text().splitlines():
  if not line.strip():continue
  expected,rel=line.split(maxsplit=1);p=ROOT/rel;assert p.exists(),f'missing {rel}';assert hashlib.sha256(p.read_bytes()).hexdigest()==expected,f'hash mismatch {rel}'
 print('[PASS] All release hashes verified.')
