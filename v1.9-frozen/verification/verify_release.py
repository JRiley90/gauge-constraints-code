import subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
checks=['verification/verify_graphs.py','verification/verify_bases.py','verification/verify_xor.py','verification/verify_rung1.py','verification/verify_track2b.py','verification/verify_analytic.py','verification/verify_manifest.py','verification/verify_manifest_tables.py','verification/verify_manuscript.py','verification/verify_hashes.py']
if __name__=='__main__':
 for c in checks:
  r=subprocess.run([sys.executable,str(ROOT/c)],cwd=ROOT)
  if r.returncode:sys.exit(r.returncode)
 print('[PASS] Read-only final release suite passed.')
