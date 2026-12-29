import sys, inspect
# Edited 29 Dec 2026 (Ed): the original hard-coded sys.path.insert(0, <local mpmath checkout>)
# was removed. Optionally point MPMATH_PATH at a local mpmath checkout; otherwise the installed mpmath is used.
import os
if os.environ.get('MPMATH_PATH'):
    sys.path.insert(0, os.environ['MPMATH_PATH'])
import mpmath as mp
print("python", sys.version.split()[0], "mpmath", mp.__version__, "file", mp.__file__, "backend", mp.libmp.BACKEND)
for fn in ("svd","svd_r","qr","lu_solve","qr_solve"):
    f = getattr(mp, fn); print(fn, inspect.signature(f))
mp.mp.dps = 60
A = mp.matrix([[1,2],[3,4],[5,7]])
for kw in ({"full_matrices": False}, {"full_matrices": True}, {}):
    try:
        r = mp.svd(A, **kw)
        print("svd", kw, "->", type(r).__name__, len(r), [ (type(x).__name__, getattr(x,'rows',None), getattr(x,'cols',None)) for x in r])
    except Exception as e: print("svd", kw, "EXC", type(e).__name__, e)
try:
    S = mp.svd_r(A, compute_uv=False); print("svd_r compute_uv=False ->", type(S).__name__, S.rows, S.cols)
except Exception as e: print("svd_r EXC", type(e).__name__, e)
for kw in ({"mode":"skinny"}, {"mode":"full"}, {}):
    try:
        Q,R = mp.qr(A, **kw); print("qr", kw, "-> Q", Q.rows, Q.cols, "R", R.rows, R.cols)
    except Exception as e: print("qr", kw, "EXC", type(e).__name__, e)
