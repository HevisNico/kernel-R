"""S0 of PLAN.md: noiseless bisection on vinit for the step of the count from k to k+1, 4 runs at a time."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
import nd
lo, hi = 0.3895, 0.3895 + 1.344e-3
log = []
def c(v):
    name = f"s0_{v*1e7:.0f}"
    if not (nd.RUNS / f"{name}.csv").exists():
        nd.run(name, f"{v:.7f}", 7)
    return nd.count(name)
klo, khi = c(lo), c(hi)
log.append((lo, klo)); log.append((hi, khi))
assert khi == klo + 1, (klo, khi)
while hi - lo > 1.5e-6:
    pts = [lo + (hi - lo) * i / 5 for i in range(1, 5)]
    with ThreadPoolExecutor(4) as ex:
        ks = list(ex.map(c, pts))
    log += list(zip(pts, ks)); print(list(zip([round(p, 7) for p in pts], ks)), flush=True)
    for p, k in zip(pts, ks):
        if k == klo: lo = p
    hi = min([p for p, k in zip(pts, ks) if k == khi] + [hi])
json.dump(dict(k=klo, v_lo=lo, v_hi=hi, v_c=(lo + hi) / 2, log=log), open("S0.json", "w"), indent=1)
print("k", klo, "v_c", (lo + hi) / 2, "bracket", lo, hi)
