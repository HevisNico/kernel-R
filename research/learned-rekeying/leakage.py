"""What an outsider who watches every spike learns about the bits (development, not preregistered).

  python3 -I leakage.py [OUT.json]       (default LEAKAGE.json; reads the evidence branches as campaign_gaps.py does)

The adversary sees, in campaign v6's noiseless network runs (N0), every read of every cell: whether it fired and, if
it fired, its latency (the latch date minus the read's last arrival), to the nanosecond, and so the network's outputs.
It never sees a memory. This is the adversary's best case: no noise, every internal spike line probed.
Targets, per cell of each function: the end bit (sign of u[port 1] - u[port 2] at the run's last slot) and the
initial bit (the same before any write).

Per (function, cell), over the instances whose stage D and N0 are done:
- one observable at a time: for every read of the cell, the AUC of its latency between the two bit values (fired
  reads only, at least 5 of each value) and the mutual information of its fired flag, each with a permutation
  p-value (2000 shuffles), Bonferroni-corrected over the observables tested for that cell and target;
- all observables at once: a kernel ridge classifier on standardised features (fired flags, and latencies with a
  missing one set to the column mean), leave-one-out accuracy, the best over three ridge strengths, against the
  same statistic on 1000 label shuffles (permutation p-value); once with the cell's own reads, once with every read
  of the network;
- positive control: the same classifier on a target the spikes do carry, whether the cell's first training unit
  needed 3 writes or more (from its word). It has to be found, which shows the test can see a leak.
Guessing, per cell: the share of each bit value and the min-entropy; between two cells of one network, the phi
coefficient of their end bits with a permutation p-value.
"""
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import campaign_gaps  # noqa: E402

RNG = np.random.default_rng(20261204)
N_SINGLE, N_MULTI = 2000, 1000


def reads(rec):
    """{observable key: (layer, index, fired, latency_ns)} for every read of the run."""
    out = {}

    def add(key, r):
        a = [x for x in r["arrivals"] if x is not None]
        fired = r["latch"] is not None
        out[key] = (r["layer"], r["index"], fired, (r["latch"] - max(a)) if fired and a else None)
    for les in rec["lessons"]:
        s = rec["slots"][les["slot"]]
        r = next(x for x in s["reads"] if x["layer"] == les["layer"] and x["index"] == les["cell"])
        add(f"lesson c{les['layer']}_{les['cell']} g{les['group']} r{les['round']}", r)
    for t in rec["tests"]:
        s = rec["slots"][t]
        p = "".join(str(b) for b in s["info"]["pattern"])
        for r in s["reads"]:
            add(f"test {p} c{r['layer']}_{r['index']}", r)
    for k, t in enumerate(rec.get("skews", [])):
        for r in rec["slots"][t]["reads"]:
            add(f"skew{k} c{r['layer']}_{r['index']}", r)
    return out


def auc(x, y):
    """AUC of x between y == 1 and y == 0 (Mann-Whitney, mid-ranks)."""
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x))
    ranks[order] = np.arange(1, len(x) + 1)
    for v in np.unique(x):                       # mid-ranks for ties
        m = x == v
        ranks[m] = ranks[m].mean()
    n1, n0 = y.sum(), len(y) - y.sum()
    return (ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def mi(a, y):
    """Mutual information (bits) between two binary vectors."""
    tot = 0.0
    for va in (0, 1):
        for vy in (0, 1):
            pxy = np.mean((a == va) & (y == vy))
            if pxy > 0:
                tot += pxy * math.log2(pxy / (np.mean(a == va) * np.mean(y == vy)))
    return tot


def single(obs, y):
    rows = []
    for key, col in obs.items():
        fired = np.array([c[0] for c in col], dtype=int)
        if 0 < fired.sum() < len(fired):
            stat = mi(fired, y)
            null = np.array([mi(fired, RNG.permutation(y)) for _ in range(N_SINGLE)])
            rows.append(dict(observable=key, kind="fired", stat=stat, p=float((1 + (null >= stat).sum()) / (1 + N_SINGLE))))
        m = fired == 1
        if m.sum() >= 10 and 5 <= y[m].sum() <= m.sum() - 5:
            lat = np.array([c[1] for c, f in zip(col, fired) if f], dtype=float)
            stat = abs(auc(lat, y[m]) - 0.5)
            null = np.array([abs(auc(lat, RNG.permutation(y[m])) - 0.5) for _ in range(N_SINGLE)])
            rows.append(dict(observable=key, kind="latency", stat=stat, auc=stat + 0.5,
                             p=float((1 + (null >= stat).sum()) / (1 + N_SINGLE))))
    k = max(len(rows), 1)
    for r in rows:
        r["p_bonferroni"] = min(1.0, r["p"] * k)
    rows.sort(key=lambda r: r["p"])
    return rows


def features(obs):
    cols = []
    for key, col in sorted(obs.items()):
        fired = np.array([c[0] for c in col], dtype=float)
        lat = np.array([c[1] if c[1] is not None else np.nan for c in col], dtype=float)
        if np.isfinite(lat).any():
            lat[~np.isfinite(lat)] = np.nanmean(lat)
        for v in (fired, lat):
            if np.isfinite(v).all() and v.std() > 0:
                cols.append((v - v.mean()) / v.std())
    return np.array(cols).T if cols else np.zeros((len(next(iter(obs.values()))), 0))


def classifier(X, y):
    """Best leave-one-out accuracy over three ridge strengths, and its permutation p-value."""
    n = len(y)
    if X.shape[1] == 0 or y.min() == y.max():
        return dict(accuracy=None, baseline=float(max(y.mean(), 1 - y.mean())), p=None, features=int(X.shape[1]))
    K = X @ X.T + 1.0                              # + 1: the intercept
    ys = 2.0 * y - 1.0
    A = []
    for lam in (0.1, 1.0, 10.0):
        H = K @ np.linalg.inv(K + lam * X.shape[1] * np.eye(n))
        d = np.diag(H)
        A.append((H - np.diag(d)) / (1 - d)[:, None])   # leave-one-out predictions = A @ labels

    def stat(lbl):
        return max(np.mean(np.sign(a @ lbl) == np.sign(lbl)) for a in A)
    s = stat(ys)
    perms = np.stack([RNG.permutation(ys) for _ in range(N_MULTI)], axis=1)
    null = np.max([np.mean(np.sign(a @ perms) == np.sign(perms), axis=0) for a in A], axis=0)
    return dict(accuracy=float(s), baseline=float(max(y.mean(), 1 - y.mean())),
                p=float((1 + (null >= s).sum()) / (1 + N_MULTI)), features=int(X.shape[1]))


def main(argv):
    data = campaign_gaps.load()
    by_fn = {}
    for inst, d in sorted(data.items()):
        rec = campaign_gaps.done(d, "N0")
        if rec:
            by_fn.setdefault(inst.split("_")[0], []).append((inst, d, rec))
    res = dict(adversary="every read of every cell of the noiseless network run N0: fired or not, latency to the ns",
               functions={})
    for fn, rows in sorted(by_fn.items()):
        obs_all = [reads(rec) for _, _, rec in rows]
        keys = sorted(set.intersection(*(set(o) for o in obs_all)))
        cells = sorted(rows[0][2]["slots"][0]["u"])
        fres = dict(instances=len(rows), observables=len(keys), cells={}, phi={})
        end_bits = {}
        for c in cells:
            L, I = int(c[1]), int(c[3])
            gaps = [(rec["slots"][-1]["u"][c][0] - rec["slots"][-1]["u"][c][1],
                     rec["slots"][0]["u"][c][0] - rec["slots"][0]["u"][c][1]) for _, _, rec in rows]
            ybits = {"end bit": np.array([g[0] > 0 for g in gaps], dtype=int),
                     "initial bit": np.array([g[1] > 0 for g in gaps], dtype=int)}
            w0 = [rec["words"].get(f"{L}/{I}/0", "") for _, _, rec in rows]
            ybits["control: first unit needs >= 3 writes"] = np.array([w.count("s") >= 3 for w in w0], dtype=int)
            end_bits[c] = ybits["end bit"]
            own = {k: [o[k][2:] for o in obs_all] for k in keys if obs_all[0][k][:2] == (L, I)}
            every = {k: [o[k][2:] for o in obs_all] for k in keys}
            Xo, Xa = features(own), features(every)
            cres = {}
            for tname, y in ybits.items():
                p1 = float(y.mean())
                one = single(own, y) if not tname.startswith("control") else []
                cres[tname] = dict(
                    share_positive=p1, min_entropy=-math.log2(max(p1, 1 - p1)) if 0 < p1 < 1 else 0.0,
                    own_reads=classifier(Xo, y), every_read=classifier(Xa, y),
                    best_single=one[:3], single_tested=len(one),
                    single_significant=[r for r in one if r["p_bonferroni"] < 0.05])
            fres["cells"][c] = cres
        for i, a in enumerate(cells):
            for b in cells[i + 1:]:
                x, y = end_bits[a].astype(float), end_bits[b].astype(float)
                if x.std() == 0 or y.std() == 0:
                    continue
                phi = float(np.corrcoef(x, y)[0, 1])
                null = np.array([np.corrcoef(x, RNG.permutation(y))[0, 1] for _ in range(N_SINGLE)])
                fres["phi"][f"{a}~{b}"] = dict(phi=phi, p=float((1 + (np.abs(null) >= abs(phi)).sum()) / (1 + N_SINGLE)))
        res["functions"][fn] = fres
    out = Path(argv[0]) if argv else HERE / "LEAKAGE.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    for fn, f in res["functions"].items():
        print(f"== {fn}: {f['instances']} instances, {f['observables']} observables")
        for c, cr in f["cells"].items():
            for t, x in cr.items():
                o, e = x["own_reads"], x["every_read"]
                fmt = lambda z: "n/a" if z["accuracy"] is None else f"{z['accuracy']:.2f} (base {z['baseline']:.2f}, p {z['p']:.3f})"
                print(f"  {c} {t:40s} share+ {x['share_positive']:.2f} Hmin {x['min_entropy']:.2f} | own {fmt(o)} | "
                      f"all {fmt(e)} | single sig. {len(x['single_significant'])}/{x['single_tested']}")
        for k, v in f["phi"].items():
            print(f"  phi {k}: {v['phi']:+.2f} (p {v['p']:.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
