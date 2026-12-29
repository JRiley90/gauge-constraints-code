import sympy as sp
u=sp.symbols('u', positive=True)
root=(sp.sqrt(226)-8)/18
assert sp.simplify(18*root**2+16*root-9)==0
assert sp.N(root,30)>0 and sp.N(root,30)<1
tau=-sp.log(root)/2
assert sp.simplify(sp.exp(-2*tau)-root)==0
print('[PASS] Exact analytic root and tau expression verified symbolically.')
