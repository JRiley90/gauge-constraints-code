#!/usr/bin/env python3
import mpmath as mp
mp.mp.dps=100
u=(mp.sqrt(226)-8)/18
c3=8+16*mp.sqrt(u)+24*u**mp.mpf("1.5")
c2p=-16*u-36*u*u
dc3=c3-mp.mpf("27.5")
a1=-dc3/c2p
tau=-mp.log(u)/2
for k,v in [("u_c",u),("tau_c2",tau),("C3_T10_tauc",c3),("C2prime",c2p),("dC3",dc3),("a1",a1)]: print(k+"="+mp.nstr(v,95))
