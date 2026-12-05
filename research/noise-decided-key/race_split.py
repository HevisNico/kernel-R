"""Nicolas's control: same as race_common.py (rho_A = 0.3, rho_B = 0.6 local; component C with rho_C = 0.6 at
fraction c), but A and B get INDEPENDENT realizations of C (C_A, C_B), same variance and same temporal correlation,
during placement and race. Only the synchronisation is removed."""
import numpy as np
rng = np.random.default_rng(91132)
def ar(prev, rho, size): return rho * prev + np.sqrt(1 - rho ** 2) * rng.normal(size=size)

def run(c, shared, rhoA=0.3, rhoB=0.6, rhoC=0.6, d=1/32, n=100, m=80, T=20000, x0=1.0, maxreads=3000):
    xA = -x0 + rng.uniform(0, d, T); xB = -x0 + rng.uniform(0, d, T)
    CA = rng.normal(size=T); CB = CA.copy() if shared else rng.normal(size=T)
    LA = rng.normal(size=T); LB = rng.normal(size=T)
    dA = np.zeros(T, bool); dB = np.zeros(T, bool); a, b = np.sqrt(c), np.sqrt(1 - c)
    def step():
        nonlocal CA, CB, LA, LB
        CA = ar(CA, rhoC, T); CB = CA if shared else ar(CB, rhoC, T)
        LA = ar(LA, rhoA, T); LB = ar(LB, rhoB, T)
    while not (dA.all() and dB.all()):
        fA = np.zeros(T, int); fB = np.zeros(T, int)
        for _ in range(n):
            step(); fA += (xA + a * CA + b * LA > 0); fB += (xB + a * CB + b * LB > 0)
        dA |= (fA >= m); dB |= (fB >= m)
        xA[~dA] += d; xB[~dB] += d
    res = np.full(T, -1); live = np.ones(T, bool)
    for _ in range(maxreads):
        if not live.any(): break
        step()
        lA = (xA + a * CA + b * LA < 0) & live; lB = (xB + a * CB + b * LB < 0) & live
        res[lA & ~lB] = 0; res[lB & ~lA] = 1; res[lA & lB] = 2; live &= ~(lA | lB)
    dec = (res == 0) | (res == 1); p = (res[dec] == 0).mean(); se = np.sqrt(p * (1 - p) / dec.sum())
    return p, 1.96 * se, (res == 2).mean(), dec.mean(), (res == -1).mean()

for c in (0.5, 0.9):
    for shared in (True, False):
        p, ci, tie, decf, unf = run(c, shared)
        print(f"c={c} {'shared C ' if shared else 'independent C'}: P(A first|decisive)={p:.4f} +- {ci:.4f}, ties {tie:.3f}, decisive {decf:.3f}, unfinished {unf:.4f}")
