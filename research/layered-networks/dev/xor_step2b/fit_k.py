"""XOR step 2b: the drift coefficient k, fitted on step 2's 104 non-zero-separation F readings. Development only.

  fit_k.py RESULTS_STEP2.json OUT.json

y = observed margin - expected margin (ns), x = separation (us), over the 104 readings with decision F and sep > 0.
  quadratic, no intercept:  y = -k * x^2   ->  k = -sum(y x^2) / sum(x^4)
  linear, no intercept:     y = -a * x     ->  a = -sum(y x)   / sum(x^2)
Reported: k, a, the rms residual of each fit, the counts by separation, and the per-cell coefficient k_c (same fit,
cell by cell, 8 readings each) with the cell's m_cal, plus the mean p1-ahead minus p2-ahead difference of y per
separation (descriptive only). k is fitted on sep <= 1.6 us; beyond it any use is an extrapolation.
"""
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
d = json.loads(src.read_text())
R = [r for r in d["readings"] if r["decision"] == "F" and r["sep_us"] > 0]
assert len(R) == 104, len(R)
xs = [r["sep_us"] for r in R]
ys = [r["observed_margin_ns"] - r["expected_margin_ns"] for r in R]
k = -sum(y * x * x for x, y in zip(xs, ys)) / sum(x ** 4 for x in xs)
a = -sum(y * x for x, y in zip(xs, ys)) / sum(x * x for x in xs)
rms_q = math.sqrt(sum((y + k * x * x) ** 2 for x, y in zip(xs, ys)) / len(R))
rms_l = math.sqrt(sum((y + a * x) ** 2 for x, y in zip(xs, ys)) / len(R))
rms_0 = math.sqrt(sum(y * y for y in ys) / len(R))
by_sep = defaultdict(list)
for x, y in zip(xs, ys):
    by_sep[x].append(y)
cells = defaultdict(list)
for r, y in zip(R, ys):
    cells[(r["seed"], r["cell"])].append((r["sep_us"], y, r["order"], r["m_cal_ns"]))
per_cell = []
for (s, c), v in sorted(cells.items()):
    kc = -sum(y * x * x for x, y, _, _ in v) / sum(x ** 4 for x, _, _, _ in v)
    per_cell.append(dict(seed=s, cell=c, m_cal_ns=v[0][3], n=len(v), k_c=round(kc, 3)))
order = {}
for sep in sorted(by_sep):
    p1 = [y for r, y in zip(R, ys) if r["sep_us"] == sep and r["order"] == "p1 ahead"]
    p2 = [y for r, y in zip(R, ys) if r["sep_us"] == sep and r["order"] == "p2 ahead"]
    order[str(sep)] = dict(n_p1=len(p1), n_p2=len(p2), mean_y_p1=round(sum(p1) / len(p1), 2), mean_y_p2=round(sum(p2) / len(p2), 2),
                           mean_p1_minus_p2=round(sum(p1) / len(p1) - sum(p2) / len(p2), 2))
res = dict(format="xor-step2b-k/1", source=dict(file=src.name, sha256=hashlib.sha256(src.read_bytes()).hexdigest()), n=len(R),
           k_ns_per_us2=k, a_ns_per_us=a, rms_quadratic_ns=rms_q, rms_linear_ns=rms_l, rms_no_correction_ns=rms_0,
           mean_y_by_sep={str(s): round(sum(v) / len(v), 2) for s, v in sorted(by_sep.items())},
           n_by_sep={str(s): len(v) for s, v in sorted(by_sep.items())}, per_cell=per_cell, port_order=order,
           note="fitted on sep <= 1.6 us (0.8, 1.2 at mean != 12.0, 1.6); any use beyond 1.6 us is an extrapolation")
out.write_text(json.dumps(res, indent=1) + "\n")
print(f"k = {k:.4f} ns/us^2  (quadratic, no intercept), rms {rms_q:.2f} ns")
print(f"a = {a:.4f} ns/us    (linear, no intercept),    rms {rms_l:.2f} ns")
print(f"no correction rms {rms_0:.2f} ns")
print("mean y by sep:", res["mean_y_by_sep"], "n:", res["n_by_sep"])
print("port order:", json.dumps(order))
for c in per_cell:
    print("  ", c)
