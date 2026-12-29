import json, sys
from fractions import Fraction as F
from decimal import Decimal, getcontext
getcontext().prec = 80
fx = json.load(open(sys.argv[1] + '/ladder_highprecision.json'))
cv = json.load(open(sys.argv[1] + '/canonical_values.json'))
# analytic tau0 from u_c = (sqrt226 - 8)/18 ; tau = -ln(u)/2  (u = exp(-2 tau))
u = (Decimal(226).sqrt() - 8) / 18
tau0 = -u.ln() / 2
print('tau0 (80-digit)  =', str(tau0)[:40], '| fixture analytic tau_c =', cv['analytic'].get('tau_c2', cv['analytic']))
A1 = F(str(cv['analytic']['a1'])) if 'a1' in cv['analytic'] else None
print('a1 =', float(A1))
rows = sorted(((F(r['g']), F(r['tau_c_hp60'])) for r in fx['rows']))
T0 = F(str(tau0))
G0 = F(1, 1000)
def solve(M, y):
    n = len(M); A = [r[:] + [y[i]] for i, r in enumerate(M)]
    for c in range(n):
        p = next(i for i in range(c, n) if A[i][c] != 0); A[c], A[p] = A[p], A[c]
        for i in range(n):
            if i != c:
                f = A[i][c] / A[c][c]; A[i] = [a - f * b for a, b in zip(A[i], A[c])]
    return [A[i][n] / A[i][i] for i in range(n)]
def lsq(xs, ys, powers):
    X = [[x ** p for p in powers] for x in xs]
    N = [[sum(X[k][i] * X[k][j] for k in range(len(xs))) for j in range(len(powers))] for i in range(len(powers))]
    b = [sum(X[k][i] * ys[k] for k in range(len(xs))) for i in range(len(powers))]
    return solve(N, b), X
wins = {'full5': rows, 'inner4': rows[:4], 'base3': rows[:3]}
res = {}
for name, w in wins.items():
    gs = [g for g, _ in w]; xs = [g / G0 for g in gs]; dt = [t - T0 for _, t in w]
    R = [d / g for d, g in zip(dt, gs)]
    b, X1 = lsq(xs, R, [0, 1, 2]); c = [b[0], b[1] / G0, b[2] / G0 ** 2]
    gm, X2 = lsq(xs, dt, [1, 2, 3]); d = [gm[0] / G0, gm[1] / G0 ** 2, gm[2] / G0 ** 3]
    r1 = max(abs(R[k] - sum(b[j] * X1[k][j] for j in range(3))) for k in range(len(w)))
    r2 = max(abs(dt[k] - sum(gm[j] * X2[k][j] for j in range(3))) for k in range(len(w)))
    res[name] = (c, d)
    print(f'\n[{name}] N={len(w)} p=3 dof={len(w)-3}' + ('  (exact interpolation; no covariance/SE reported)' if len(w) == 3 else ''))
    print('  Model I : c0=%.12g c1=%.10g c2=%.8g   Linf resid(R)=%.2e' % (float(c[0]), float(c[1]), float(c[2]), float(r1)))
    print('  Model II: d1=%.12g d2=%.10g d3=%.8g   Linf resid(dtau)=%.2e' % (float(d[0]), float(d[1]), float(d[2]), float(r2)))
    print('  c0-a1=%.3e  d1-a1=%.3e  c1-d2=%.4f  c1-(-8.404)=%.4f' % (float(c[0]-A1), float(d[0]-A1), float(c[1]-d[1]), float(c[1]+F(8404,1000))))
    print('  criteria: c0 %s | d1 %s | |c1-d2|<=0.05 %s | |c1+8.404|<=0.02 %s' % (
        abs(c[0]-A1) <= F(5,10**6), abs(d[0]-A1) <= F(5,10**6), abs(c[1]-d[1]) <= F(5,100), abs(c[1]+F(8404,1000)) <= F(2,100)))
print('\nThird-order stability vs full5 (10% and sign):')
for lab, idx in (('c2', (0, 2)), ('d3', (1, 2))):
    ref = res['full5'][idx[0]][idx[1]]
    for n in ('inner4', 'base3'):
        v = res[n][idx[0]][idx[1]]
        print(f'  {lab} {n}: {float(v):.6g} vs full {float(ref):.6g}  rel dev {float(abs(v-ref)/abs(ref)):.3f}  sign_same={v*ref>0}  within10%={abs(v-ref)<=F(1,10)*abs(ref) and v*ref>0}')
