"""XOR step 2b, helper H2: the 22 runs per seed (coordinator, PLAN_STEP2B sections 2, 3 and 9) and the check of the driver's
dates (grid_replay3.py's own formula) against PREDICTION_STEP2B.json, in "readings" and in "control"."""
import json, sys
SEPS = [2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8, 9.6]
RUNS = [(12.0, s, a, b) for s in SEPS for a, b in (("p1first", "p2first"), ("p2first", "p1first"))] + \
       [(12.0, 1.6, "p1first", "p2first"), (12.0, 1.6, "p2first", "p1first")]
def times(mean, sep, o):
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return (lo, hi) if o == "p1first" else (hi, lo)
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); seeds = [int(s) for s in sys.argv[2:]]
    bad, n = [], 0
    for s in seeds:
        for mean, sep, o0, o1 in RUNS:
            part = "control" if sep == 1.6 else "readings"
            for c, o in (("c1_0", o0), ("c1_1", o1)):
                lab = "p1 ahead" if o == "p1first" else "p2 ahead"
                rows = [r for r in d[part] if r["seed"] == s and r["cell"] == c and r["sep_us"] == sep and r["mean_us"] == mean and r["order"] == lab]
                n += 1
                if len(rows) != 1 or tuple(rows[0]["dates_p1_p2_us"]) != times(mean, sep, o):
                    bad.append((part, s, c, sep, o, [r["dates_p1_p2_us"] for r in rows], times(mean, sep, o)))
    cov = {p: sum(1 for r in d[p] if r["seed"] in seeds) for p in ("readings", "control")}
    print(json.dumps(dict(readings_checked=n, in_seal_for_these_seeds=cov, mismatches=bad)))
    sys.exit(1 if bad or n != sum(cov.values()) else 0)
