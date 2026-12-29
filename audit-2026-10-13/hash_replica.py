#!/usr/bin/env python3
import os,sys,hashlib,io,tarfile,json
from pathlib import Path
root=Path(sys.argv[1]).resolve()
rows=[]
for dp,dn,fn in os.walk(root):
 dn[:]=sorted(d for d in dn if d not in ('.git','manuscript','__pycache__'))
 for f in sorted(fn):
  if f in ('SHA256SUMS','release_info.tex') or f.endswith('.pyc'): continue
  p=Path(dp)/f; rows.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}")
sums=('\n'.join(rows)+'\n').encode()
def build(exclude):
 b=io.BytesIO()
 with tarfile.open(fileobj=b,mode='w',format=tarfile.PAX_FORMAT) as t:
  for dp,dn,fn in os.walk(root):
   dn[:]=sorted(d for d in dn if d not in ('.git','manuscript','__pycache__'))
   for f in sorted(fn):
    if f=='release_info.tex' or f.endswith('.pyc') or (exclude and f=='SHA256SUMS'):continue
    p=Path(dp)/f; rel=p.relative_to(root).as_posix(); data=sums if f=='SHA256SUMS' else p.read_bytes()
    ti=tarfile.TarInfo(rel);ti.size=len(data);ti.mtime=0;ti.uid=ti.gid=0;ti.uname=ti.gname='';ti.mode=0o644;t.addfile(ti,io.BytesIO(data))
 return b.getvalue()
for label,exclude in [('A_source_algorithm_includes_SHA256SUMS',False),('B_variant_excludes_SHA256SUMS',True)]:
 b=build(exclude);print(json.dumps({'replica':label,'input_root':str(root),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}))
