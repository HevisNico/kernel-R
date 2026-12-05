"""Nicolas's test: two different local slow noises (AR(1), rho_A = 0.3, rho_B = 0.6) plus a COMMON slow source C
(AR(1), rho_C), mixed at fraction c of the variance, total variance 1 per branch:
  e_i = sqrt(c) * C + sqrt(1 - c) * L_i.
Both cells are placed in parallel (same clock, so the same C), block stop n = 100, m = 80, d = 1/32, then race read
by read. Reports P(A first | decisive), ties, unfinished races (no landing within maxreads)."""
import numpy as np
rng = np.random.default_rng(84439)
def ar(prev, rho, size): return rho * prev + np.sqrt(1 - rho ** 2) * rng.normal(size=size)

def run(c, rhoA=0.3, rhoB=0.6, rhoC=0.6, d=1/32, n=100, m=80, T=20000, x0=1.0, maxreads=3000):
    xA = np.full(T, -x0) + rng.uniform(0, d, T); xB = np.full(T, -x0) + rng.uniform(0, d, T)
    C = rng.normal(size=T); LA = rng.normal(size=T); LB = rng.normal(size=T)
    dA = np.zeros(T, bool); dB = np.zeros(T, bool)
    a, b = np.sqrt(c), np.sqrt(1 - c)
    while not (dA.all() and dB.all()):           # parallel placement, block by block
        fA = np.zeros(T, int); fB = np.zeros(T, int)
        for _ in range(n):
            C = ar(C, rhoC, T); LA = ar(LA, rhoA, T); LB = ar(LB, rhoB, T)
            fA += (xA + a * C + b * LA > 0); fB += (xB + a * C + b * LB > 0)
        okA = (fA >= m) & ~dA; okB = (fB >= m) & ~dB
        dA |= okA; dB |= okB
        xA[~dA] += d; xB[~dB] += d
    res = np.full(T, -1); live = np.ones(T, bool)
    for _ in range(maxreads):
        if not live.any(): break
        C = ar(C, rhoC, T); LA = ar(LA, rhoA, T); LB = ar(LB, rhoB, T)
        lA = (xA + a * C + b * LA < 0) & live; lB = (xB + a * C + b * LB < 0) & live
        res[lA & ~lB] = 0; res[lB & ~lA] = 1; res[lA & lB] = 2
        live &= ~(lA | lB)
    dec = (res == 0) | (res == 1); p = (res[dec] == 0).mean(); se = np.sqrt(p * (1 - p) / dec.sum())
    return p, 1.96 * se, (res == 2).mean(), (res == -1).mean()

print("rho_A=0.3, rho_B=0.6 (local), 20000 races per row")
for rhoC in (0.6, 0.9):
    for c in (0.0, 0.25, 0.5, 0.75, 0.9):
        p, ci, tie, unf = run(c, rhoC=rhoC)
        print(f"rho_C={rhoC} c={c:.2f}: P(A first|decisive)={p:.4f} +- {ci:.4f}, ties {tie:.3f}, unfinished {unf:.4f}")
print("control: equal local rho (0.6, 0.6), c = 0 and 0.5, rho_C = 0.6")
for c in (0.0, 0.5):
    p, ci, tie, unf = run(c, rhoA=0.6, rhoB=0.6)
    print(f"c={c}: P={p:.4f} +- {ci:.4f}, ties {tie:.3f}, unfinished {unf:.4f}")
