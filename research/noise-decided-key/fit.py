"""T1 fit (PLAN.md): max likelihood of P(count = k) = Phi((x0 - d)/s)^2 and of the one-read model Phi((x0 - d)/s).
python3 fit.py [prefix] [k]  -> prints the fits and writes FIT_<prefix>.json"""
import sys, glob, os, json
from math import erf, sqrt, log
import numpy as np
import nd
pre = sys.argv[1] if len(sys.argv) > 1 else "t1"; K = int(sys.argv[2]) if len(sys.argv) > 2 else 4
DOSE_UV = 1343.5
Phi = lambda z: 0.5 * (1 + erf(z / sqrt(2)))
data = []
for f in sorted(glob.glob(f"runs/{pre}_d*_r*.csv")):
    n = os.path.basename(f)[:-4]; c = nd.count(n)
    if c is not None: data.append((int(n.split("_d")[1].split("_")[0]), c == K))
def ll(x0, s, power):
    t = 0.0
    for d, isk in data:
        q = min(max(Phi((x0 - d) / s) ** power, 1e-12), 1 - 1e-12)
        t += log(q if isk else 1 - q)
    return t
out = {"n": len(data), "k": K, "dose_uV": DOSE_UV}
for name, power in (("two_reads", 2), ("one_read", 1)):
    best = max(((ll(x0, s, power), x0, s) for x0 in np.arange(-150, 150.1, 1) for s in np.arange(2, 200.1, 1)))
    L, x0, s = best
    # profile likelihood interval for s (drop of 1.92)
    prof = [(s2, max(ll(x, s2, power) for x in np.arange(x0 - 60, x0 + 60.1, 1))) for s2 in np.arange(2, 200.1, 1)]
    ci = [s2 for s2, l2 in prof if l2 >= L - 1.92]
    sweet = x0 - 0.545 * s if power == 2 else x0
    out[name] = dict(loglik=L, x0_uV=float(x0), sigma_uV=float(s), sigma_ci_uV=[float(min(ci)), float(max(ci))],
                     sigma_write=float(s / DOSE_UV), sweet_spot_uV=float(sweet))
    print(name, json.dumps(out[name]))
json.dump(out, open(f"FIT_{pre}.json", "w"), indent=1)
