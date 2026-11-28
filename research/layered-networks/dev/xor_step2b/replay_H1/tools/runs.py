"""H1 step 2b: the 44 runs (22 per seed) and the date check against PREDICTION_STEP2B.json (dates only, no call read).
  runs.py PREDICTION_STEP2B.json  -> prints the run list as JSON lines and exits 1 on any date mismatch"""
import json, sys
SEEDS = (69446, 69132)
SEPS = (2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8, 9.6)
def dates(mean, sep, order):                      # exactly grid_replay3.py's
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return [lo, hi] if order == "p1first" else [hi, lo]
runs = []
for s in SEEDS:
    for sep in SEPS:
        runs += [dict(seed=s, kind="grid", mean=12.0, sep=sep, o10="p1first", o11="p2first", name="net"),
                 dict(seed=s, kind="grid", mean=12.0, sep=sep, o10="p2first", o11="p1first", name="swap")]
    runs += [dict(seed=s, kind="control", mean=12.0, sep=1.6, o10="p1first", o11="p2first", name="net"),
             dict(seed=s, kind="control", mean=12.0, sep=1.6, o10="p2first", o11="p1first", name="swap")]
P = json.load(open(sys.argv[1]))
OMAP = {"p1first": "p1 ahead", "p2first": "p2 ahead"}
bad, seen = [], {"readings": 0, "control": 0}
for r in runs:
    key = "control" if r["kind"] == "control" else "readings"
    for cell, o in (("c1_0", r["o10"]), ("c1_1", r["o11"])):
        m = [x for x in P[key] if x["seed"] == r["seed"] and x["cell"] == cell and abs(x["sep_us"] - r["sep"]) < 1e-9
             and abs(x["mean_us"] - r["mean"]) < 1e-9 and x["order"] == OMAP[o]]
        d = dates(r["mean"], r["sep"], o)
        if len(m) != 1 or [round(v, 6) for v in m[0]["dates_p1_p2_us"]] != d:
            bad.append((r, cell, o, d, [x["dates_p1_p2_us"] for x in m]))
        else:
            seen[key] += 1
        r.setdefault("dates", {})[cell] = d
mine = {k: sum(1 for x in P[k] if x["seed"] in SEEDS) for k in ("readings", "control")}
print(json.dumps(dict(runs=len(runs), matched=seen, in_prediction_for_H1_seeds=mine, mismatches=len(bad))), file=sys.stderr)
for b in bad: print("MISMATCH", b, file=sys.stderr)
for i, r in enumerate(runs): print(json.dumps(dict(r, idx=i)))
sys.exit(1 if bad or seen != mine else 0)
