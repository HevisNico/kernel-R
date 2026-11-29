"""H1 step-3 replays: the 108 runs (27 per seed) and the date check against PREDICTION_STEP3.json (dates only).
  runs.py PREDICTION_STEP3.json > RUNS.jsonl ; exit 1 on any mismatch or coverage error"""
import json, sys
SEEDS = (51105, 86904, 58325, 96590)
SEPS = (0.8, 1.6, 2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8, 9.6)
def dates(mean, sep, order):                      # exactly grid_replay3.py's
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return [lo, hi] if order == "p1first" else [hi, lo]
ns = lambda d: [round(1000 * x) for x in d]
runs = []
for s in SEEDS:
    runs.append(dict(seed=s, kind="control", mean=12.0, sep=0.0, o10="p1first", o11="p2first", name="zero"))
    for sep in SEPS:
        runs += [dict(seed=s, kind="grid", mean=12.0, sep=sep, o10="p1first", o11="p2first", name="net"),
                 dict(seed=s, kind="grid", mean=12.0, sep=sep, o10="p2first", o11="p1first", name="swap")]
    runs += [dict(seed=s, kind="complement", mean=12.2, sep=2.0, o10="p1first", o11="p2first", name="net"),
             dict(seed=s, kind="complement", mean=12.2, sep=2.0, o10="p2first", o11="p1first", name="swap")]
P = json.load(open(sys.argv[1]))
KEY = {"grid": "readings", "control": "control", "complement": "complement"}
OMAP = {"p1first": "p1 ahead", "p2first": "p2 ahead"}
entries = {k: [(i, x) for i, x in enumerate(P[k]) if x["seed"] in SEEDS] for k in KEY.values()}
used, bad = {k: {} for k in KEY.values()}, []
for ri, r in enumerate(runs):
    k = KEY[r["kind"]]
    for cell, o in (("c1_0", r["o10"]), ("c1_1", r["o11"])):
        d = dates(r["mean"], r["sep"], o)
        m = [(i, x) for i, x in entries[k] if x["seed"] == r["seed"] and x["cell"] == cell
             and round(1000 * x["sep_us"]) == round(1000 * r["sep"]) and round(1000 * x["mean_us"]) == round(1000 * r["mean"])
             and (x["order"] == OMAP[o] or (r["sep"] == 0 and x["order"] == "simultaneous"))]
        if len(m) != 1 or ns(m[0][1]["dates_p1_p2_us"]) != ns(d):
            bad.append(dict(run=ri, cell=cell, order=o, driver_ns=ns(d), sealed=[x["dates_p1_p2_us"] for _, x in m])); continue
        i = m[0][0]
        if i in used[k]: bad.append(dict(run=ri, cell=cell, dup_entry=(k, i))); continue
        used[k][i] = ri
        r.setdefault("dates_ns", {})[cell] = ns(d); r.setdefault("entries", {})[cell] = [k, i]
uncovered = {k: [i for i, _ in entries[k] if i not in used[k]] for k in entries}
per_seed = {s: sum(1 for k in entries for i, x in entries[k] if x["seed"] == s) for s in SEEDS}
print(json.dumps(dict(runs=len(runs), entries_per_seed=per_seed, covered={k: len(v) for k, v in used.items()},
                      uncovered=uncovered, mismatches=len(bad))), file=sys.stderr)
for b in bad: print("MISMATCH", json.dumps(b), file=sys.stderr)
for i, r in enumerate(runs): print(json.dumps(dict(r, idx=i)))
sys.exit(1 if bad or any(uncovered.values()) or len(runs) != 108 else 0)
