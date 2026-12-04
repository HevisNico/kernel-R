"""Second abstract Monte Carlo (coordinator's four points): error bars, adversarial start offsets within d,
tie share, and AR(1) slow noise. No circuit. python3 race_mc2.py

Cell: margin x starts at -x0 + offset (offset in [0, d), chosen by the holder). Blocks of n non-writing reads at
fixed x; read j fires if x + e_j > 0, e_j AR(1): e_j = rho e_{j-1} + sqrt(1 - rho^2) sigma w_j (rho is the
correlation between consecutive reads; the noise state carries over between blocks). Stop at the first block with
>= m fires, else x += d. Race: per joint read, cell i lands if x_i + e_i < 0 (AR(1) continues, independent between
cells). The race is simulated read by read, so slow noise enters the race too.
"""
import numpy as np
rng = np.random.default_rng(560471)

def place(sigma, rho, d, n, m, offset, trials, x0=1.0):
    x = np.full(trials, -x0 + offset); e = rng.normal(0, sigma, trials)
    done = np.zeros(trials, bool); a = np.sqrt(1 - rho ** 2)
    while not done.all():
        idx = np.where(~done)[0]; fires = np.zeros(len(idx), int)
        for _ in range(n):
            e[idx] = rho * e[idx] + a * sigma * rng.normal(size=len(idx))
            fires += (x[idx] + e[idx] > 0)
        ok = fires >= m
        done[idx[ok]] = True; x[idx[~ok]] += d
    return x, e

def race(xA, eA, sA, rA, xB, eB, sB, rB, maxreads=2000):
    n = len(xA); res = np.full(n, -1)          # 0: A first, 1: B first, 2: tie
    aA, aB = np.sqrt(1 - rA ** 2), np.sqrt(1 - rB ** 2)
    live = np.ones(n, bool)
    for _ in range(maxreads):
        i = np.where(live)[0]
        if len(i) == 0: break
        eA[i] = rA * eA[i] + aA * sA * rng.normal(size=len(i)); eB[i] = rB * eB[i] + aB * sB * rng.normal(size=len(i))
        lA = xA[i] + eA[i] < 0; lB = xB[i] + eB[i] < 0
        res[i[lA & ~lB]] = 0; res[i[lB & ~lA]] = 1; res[i[lA & lB]] = 2
        live[i[lA | lB]] = False
    return res

def summary(res):
    dec = res[(res == 0) | (res == 1)]; k = (dec == 0).sum(); N = len(dec)
    p = k / N; se = np.sqrt(p * (1 - p) / N)
    return p, se, (res == 2).mean()

T = 6000
print("1) error bars, white noise, random offsets, n = 100, f = 0.8")
for d in (1/8, 1/32):
    for r in (0.9, 1.0, 1.1):
        xA, eA = place(1.0, 0.0, d, 100, 80, rng.uniform(0, d, T), T)
        xB, eB = place(r, 0.0, d, 100, 80, rng.uniform(0, d, T), T)
        p, se, tie = summary(race(xA, eA, 1.0, 0.0, xB, eB, r, 0.0))
        print(f"   d={d:.4f} sB/sA={r}: P(A first)={p:.4f} +- {1.96*se:.4f} (95%), ties {tie:.3f}")

print("2) adversarial offsets within d (grid 0, d/3, 2d/3 for each cell), sB/sA = 1.0 and 1.1, white noise, n = 100")
for d in (1/8, 1/32):
    for r in (1.0, 1.1):
        best = []
        for oA in (0, d/3, 2*d/3):
            for oB in (0, d/3, 2*d/3):
                xA, eA = place(1.0, 0.0, d, 100, 80, oA, T); xB, eB = place(r, 0.0, d, 100, 80, oB, T)
                p, se, tie = summary(race(xA, eA, 1.0, 0.0, xB, eB, r, 0.0)); best.append((abs(p - 0.5), p, se, oA, oB))
        w = max(best)
        print(f"   d={d:.4f} sB/sA={r}: worst P(A first)={w[1]:.4f} +- {1.96*w[2]:.4f} at offsets ({w[3]:.3f},{w[4]:.3f})")

print("3) ties against n (white, d = 1/32, sB/sA = 1)")
for n, m in ((20, 16), (100, 80), (400, 320)):
    xA, eA = place(1.0, 0.0, 1/32, n, m, rng.uniform(0, 1/32, T), T); xB, eB = place(1.0, 0.0, 1/32, n, m, rng.uniform(0, 1/32, T), T)
    p, se, tie = summary(race(xA, eA, 1.0, 0.0, xB, eB, 1.0, 0.0)); print(f"   n={n}: P(A first)={p:.4f} +- {1.96*se:.4f}, ties {tie:.3f}")

print("4) AR(1) slow noise, d = 1/32, n = 100, sB/sA = 1.0 and 1.1; rho_A, rho_B")
for rA, rB in ((0.3, 0.3), (0.6, 0.6), (0.9, 0.9), (0.3, 0.6), (0.6, 0.9)):
    for r in (1.0, 1.1):
        xA, eA = place(1.0, rA, 1/32, 100, 80, rng.uniform(0, 1/32, T), T); xB, eB = place(r, rB, 1/32, 100, 80, rng.uniform(0, 1/32, T), T)
        p, se, tie = summary(race(xA, eA, 1.0, rA, xB, eB, r, rB))
        print(f"   rho=({rA},{rB}) sB/sA={r}: P(A first)={p:.4f} +- {1.96*se:.4f}, ties {tie:.3f}")
