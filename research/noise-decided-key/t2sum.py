"""T2 summary (PLAN.md): P(k) with a 95 % Wilson interval and the min-entropy interval. Writes T2.json."""
import glob, os, json
from math import sqrt, log2
import nd
K = 4
res = {os.path.basename(f)[:-4]: nd.count(os.path.basename(f)[:-4]) for f in sorted(glob.glob("runs/t2_r*.csv"))}
n = sum(1 for c in res.values() if c is not None); x = sum(1 for c in res.values() if c == K)
z = 1.96; p = x / n
c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
lo, hi = c - h, c + h
hm = lambda q: -log2(max(q, 1 - q))
hmin_hi = 1.0 if lo <= 0.5 <= hi else max(hm(lo), hm(hi))
out = dict(n=n, k=K, n_k=x, n_undecided=sum(1 for c in res.values() if c is None), p_k=p, wilson95=[lo, hi],
           hmin=hm(p), hmin95=[min(hm(lo), hm(hi)), hmin_hi], counts=res)
json.dump(out, open("T2.json", "w"), indent=1)
print({k: v for k, v in out.items() if k != "counts"})
