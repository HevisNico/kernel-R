"""Native check (scratch): nominal model/CELL.md laws (integrator adapted from research/reset-remainder/writemap.py,
three ports, vectorised over probes; energy gate assumed open). One read: port P gets a canonical pulse at time T0,
port Q at T0+Delta (or swapped order). Measures the writes: dz per port in doses (0.6), db in doses (0.1), fires.
Usage: python3 -B native2.py OUT.json"""
import json, math, sys
import numpy as np
A = math.log(4); KAPPA = 0.5; R = 0.1; RM = 1 / 40
Q_FIRE, Q_FAST, Q_REOPEN = 1.0, 0.25, 0.1
M_MARK, M_SILENT, M_ERROR, M_READY = 1.0, 0.8, 0.1, 1 / 40
L_M = math.log(5 / 4) / (1 / 50); L_S = math.log(8) / (53 / 50); L_E = math.log(4) / (3 / 20)
H = lambda u: A / (A - KAPPA) * (math.exp(-KAPPA * u) - math.exp(-A * u))
M_GAIN = (1 - RM) / H(1 / 50)
Z_CAP, B_CAP = math.log(4), 1.1
B0 = 2 / 25
DT = 1e-4

def run(times, amps, z0, T_END):
    """times, amps: (n,3) arrays (nan = no pulse). z0: (n,3). Returns z, b, fire lists."""
    n = times.shape[0]
    q = np.full(n, R); P = np.zeros(n, int)
    m = np.full((n, 3), RM); Hm = np.zeros((n, 3), int)
    z = z0.copy(); b = np.full(n, B0); fires = [[] for _ in range(n)]
    tt = np.nan_to_num(times, nan=1e9)
    for k in range(int(T_END / DT)):
        t = k * DT
        u = t - tt
        act = (u >= 0) & (u < 1)
        p = np.where(act, amps * A * np.exp(-A * np.clip(u, 0, 1)), 0.0)
        ready = P == 0
        g = np.exp(z)
        dq = np.where(P == 0, KAPPA * (R - q) + (g * p).sum(1), np.where(P == 1, -A * q, -b * q))
        q = q + DT * dq
        f = ready & (q >= Q_FIRE)
        if f.any():
            for i in np.nonzero(f)[0]: fires[i].append(round(t, 4))
            P = np.where(f, 1, P)
        s1 = (P == 1) & (q <= Q_FAST); P = np.where(s1, 2, P)
        s2 = (P == 2) & (q <= Q_REOPEN); q = np.where(s2, Q_REOPEN, q); P = np.where(s2, 0, P)
        vm = np.where(Hm == 1, L_M * m, 0.0); ve = np.where(Hm == 3, L_E * m, 0.0)
        dm = np.where(Hm == 0, KAPPA * (RM - m) + M_GAIN * p, np.where(Hm == 1, -vm, np.where(Hm == 2, -L_S * m, -ve)))
        b = np.minimum(B_CAP, b + DT * 0.5 * vm.sum(1) * (~ready))
        z = np.minimum(Z_CAP, z + DT * 8 * ve * ready[:, None])
        m = m + DT * dm
        Hm = np.where((Hm == 0) & (m >= M_MARK), 1, np.where((Hm == 1) & (m <= M_SILENT), 2,
             np.where((Hm == 2) & (m <= M_ERROR), 3, np.where((Hm == 3) & (m <= M_READY), 0, Hm))))
    return z, b, fires

def main(outp):
    configs = {"asym_P_fires_alone(2.0,1.2)": (2.0, 1.2), "AND(1.2,1.2)": (1.2, 1.2), "both_silent(0.6,0.6)": (0.6, 0.6)}
    deltas = np.round(np.concatenate([np.arange(0, 4, 0.1), np.arange(4, 24.01, 0.5)]), 3)
    rows = []; T, AM, Z0 = [], [], []
    T0 = 1.0
    for name, (gp, gq) in configs.items():
        for d in deltas:
            for order in ("P_first", "Q_first"):
                tp, tq = (T0, T0 + d) if order == "P_first" else (T0 + d, T0)
                T.append([tp, tq, np.nan]); AM.append([1.0, 1.0, 0.0]); Z0.append([math.log(gp), math.log(gq), math.log(0.3)])
                rows.append(dict(config=name, delta=float(d), order=order))
    T = np.array(T); AM = np.array(AM); Z0 = np.array(Z0)
    z, b, fires = run(T, AM, Z0, T0 + deltas.max() + 26.0)
    for i, r in enumerate(rows):
        r["dzP"] = round((z[i, 0] - Z0[i, 0]) / 0.6, 5); r["dzQ"] = round((z[i, 1] - Z0[i, 1]) / 0.6, 5)
        r["db"] = round((b[i] - B0) / 0.1, 5); r["fires"] = fires[i]
    out = dict(note="development; nominal CELL.md laws, one cell, energy gate open", rows=rows)
    open(outp, "w").write(json.dumps(out) + "\n")
    for name in configs:
        print("==", name)
        for d in deltas:
            a = [r for r in rows if r["config"] == name and r["delta"] == d]
            x, y = a
            diff = max(abs(x[k] - y[k]) for k in ("dzP", "dzQ", "db"))
            print(f"Δ={d:5.2f}  P_first dzP={x['dzP']:.3f} dzQ={x['dzQ']:.3f} db={x['db']:.3f} nf={len(x['fires'])} | "
                  f"Q_first dzP={y['dzP']:.3f} dzQ={y['dzQ']:.3f} db={y['db']:.3f} nf={len(y['fires'])} | swapdiff={diff:.4f}")

if __name__ == "__main__":
    main(sys.argv[1])
