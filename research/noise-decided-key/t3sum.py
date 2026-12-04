"""T3 summary (PLAN.md). Writes T3.json."""
import glob, os, json
import numpy as np
import nd
DOSE = 1.3435e-3
out = {"t3a": {}, "t3b": {}}
def ff_end(f):
    for i in range(len(f) - 1):
        if f[i] and f[i + 1]: return i + 1
for path in sorted(glob.glob("runs/t3a_r*.csv")):
    n = os.path.basename(path)[:-4]; r = n.split("_")[1]
    a, b = nd.rows(n), nd.rows(f"t2_{r}")
    fa = [int(x["fired"]) for x in a]; e = ff_end(fa)
    same = nd.count(n) == nd.count(f"t2_{r}") and all(abs(float(x["vmem1"]) - float(y["vmem1"])) <= 1e-6 for x, y in zip(a[:9], b[:9]))
    v = np.array([float(x["vmem1"]) for x in a])
    out["t3a"][n] = dict(count=nd.count(n), t2_count=nd.count(f"t2_{r}"), prefix_repeats_t2=bool(same),
                         word="".join("F" if x else "s" for x in fa), silent_after_ff=int(sum(1 for x in fa[e + 1:] if not x)),
                         vmem1_change_after_ff_mV=float(1e3 * (v[-1] - v[e])), vmem1_range_after_ff_mV=float(1e3 * (v[e:].max() - v[e:].min())))
b = {}
for path in sorted(glob.glob("runs/t3b_r*.csv")):
    n = os.path.basename(path)[:-4]; a = nd.rows(n); fa = [int(x["fired"]) for x in a]
    b[n] = dict(count=nd.count(n), writes=int(sum(1 for x in fa if not x)), word="".join("F" if x else "s" for x in fa),
                vmem1=[float(x["vmem1"]) for x in a])
out["t3b"] = {n: {k: v for k, v in d.items() if k != "vmem1"} for n, d in b.items()}
ks = {d["count"]: n for n, d in b.items()}
if 4 in ks and 5 in ks and len(b) == 2:
    diff = np.array(b[ks[4]]["vmem1"]) - np.array(b[ks[5]]["vmem1"])
    out["t3b_pair"] = dict(k_run=ks[4], k1_run=ks[5], median_last100_mV=float(1e3 * np.median(diff[-100:])),
                           half_dose_mV=1e3 * DOSE / 2, diff_every10_mV=[round(1e3 * x, 3) for x in diff[::10]])
else:
    out["t3b_pair"] = "no k / k+1 pair formed: counts " + str({n: d["count"] for n, d in b.items()})
json.dump(out, open("T3.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:4000])
