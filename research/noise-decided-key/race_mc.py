"""Monte Carlo of the abstract model (no circuit): placement in probability units, then a race. NOTES/RESULTS context.

Each cell starts at margin -x0 (silent). Block stop: n non-writing reads at a fixed margin x; read fires with
probability Phi(x/sigma) (white Gaussian noise). If at least m of n fire, stop; otherwise one fine write x += d and a
new block. At stop the true landing hazard is h = 1 - Phi(x/sigma). Race of two cells: per joint read each lands with
its own h; P(A first | decisive) = hA(1-hB) / (hA(1-hB) + hB(1-hA)). Writes are one-sided: no step back.
python3 race_mc.py
"""
import numpy as np
from math import erf, sqrt
rng = np.random.default_rng(560470)
Phi = np.vectorize(lambda z: 0.5 * (1 + erf(z / sqrt(2))))

def place(sigma, d, n, m, x0=1.0, trials=4000):
    x = np.full(trials, -x0)
    done = np.zeros(trials, bool)
    while not done.all():
        p = Phi(x[~done] / sigma)
        fires = rng.binomial(n, p)
        ok = fires >= m
        idx = np.where(~done)[0]
        done[idx[ok]] = True
        x[idx[~ok]] += d
    return 1 - Phi(x / sigma)          # hazard at stop

def race(hA, hB):
    a, b = hA * (1 - hB), hB * (1 - hA)
    return a / (a + b), (hA * hB) / (a + b + hA * hB)

print("target f = m/n; sigma_A = 1; base x0 = 1 (in sigma_A units)")
print(" d    n   f    sB/sA   mean hA  mean hB  P(A first|decisive)  tie share")
for d in (1/8, 1/32, 1/64):
    for n, m in ((20, 16), (100, 80)):
        for r in (0.9, 1.0, 1.1):
            hA = place(1.0, d, n, m); hB = place(r, d, n, m)
            # pair random placements of A and B
            pa, tie = race(hA, hB[rng.permutation(len(hB))])
            print(f"{d:.4f} {n:4d} {m/n:.2f}  {r:.1f}    {hA.mean():.3f}    {hB.mean():.3f}     {pa.mean():.4f}            {tie.mean():.3f}")
print("\nFor comparison, placement in voltage units at the same mean hazard (z fixed for A, B with sigma ratio r):")
for r in (0.9, 1.1):
    z = 0.8416   # Phi(z) = 0.8
    hA = 1 - Phi(z); hB = 1 - Phi(z / r)
    print(f"sB/sA = {r}: P(A first|decisive) = {race(hA, hB)[0]:.4f}")
