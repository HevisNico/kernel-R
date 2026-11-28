"""The 9 runs per seed (PLAN_STEP2 section 3, the coordinator's list) and the check of the driver's dates against PREDICTION_STEP2.json."""
import json, sys
RUNS = [(12.0, 0.0, "p1first", "p1first"), (12.0, 0.8, "p1first", "p2first"), (12.0, 0.8, "p2first", "p1first"),
        (12.0, 1.6, "p1first", "p2first"), (12.0, 1.6, "p2first", "p1first"), (11.8, 1.2, "p1first", "p2first"),
        (11.8, 1.2, "p2first", "p1first"), (12.2, 1.2, "p1first", "p2first"), (12.2, 1.2, "p2first", "p1first")]
def times(mean, sep, o):                      # grid_replay3.py's own formula
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return (lo, hi) if o == "p1first" else (hi, lo)
def order_label(sep, o):
    return "simultaneous" if sep == 0 else ("p1 ahead" if o == "p1first" else "p2 ahead")
if __name__ == "__main__":
    pred = json.load(open(sys.argv[1]))["readings"]
    seeds = [int(s) for s in sys.argv[2:]]
    bad, n = [], 0
    for s in seeds:
        for mean, sep, o0, o1 in RUNS:
            for c, o in (("c1_0", o0), ("c1_1", o1)):
                rows = [r for r in pred if r["seed"] == s and r["cell"] == c and r["sep_us"] == sep and r["mean_us"] == mean
                        and r["order"] == order_label(sep, o)]
                n += 1
                if len(rows) != 1 or tuple(rows[0]["dates_p1_p2_us"]) != times(mean, sep, o):
                    bad.append((s, c, mean, sep, o, [r["dates_p1_p2_us"] for r in rows], times(mean, sep, o)))
    cov = sum(1 for r in pred if r["seed"] in seeds)
    print(json.dumps(dict(readings_checked=n, readings_in_seal_for_these_seeds=cov, mismatches=bad)))
    sys.exit(1 if bad or n != cov else 0)
