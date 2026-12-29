from pathlib import Path
import subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 tex=(ROOT/'manuscript/gauge_constraints_cycle_multiplicity_v1.9.tex').read_text()
 assert tex.count(r'\input{generated/table1.tex}')==1
 assert (ROOT/'manuscript/generated/table1.tex').exists()
 print('[PASS] Manuscript integration verified.')
