"""XOR step 3 replays, helper H2: the 27 runs per seed (coordinator's brief) and the check, in integer ns, that the dates the
driver applies (grid_replay3.py's own formula) equal dates_p1_p2_us of every sealed entry of these seeds ("readings",
"control", "complement"), with each entry covered by exactly one run and each run covering only sealed entries."""
import json, sys
SEPS = [0.8, 1.6, 2.4, 3.2, 4.0, 4.8, 5.6, 6.4, 7.2, 8.0, 8.8, 9.6]
RUNS = [(12.0, 0.0, "p1first", "p2first")] + \
       [(12.0, s, a, b) for s in SEPS for a, b in (("p1first", "p2first"), ("p2first", "p1first"))] + \
       [(12.2, 2.0, "p1first", "p2first"), (12.2, 2.0, "p2first", "p1first")]
def times(mean, sep, o):
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return (lo, hi) if o == "p1first" else (hi, lo)
ns = lambda t: tuple(round(1000 * x) for x in t)
def label(sep, o):
    return "simultaneous" if sep == 0 else ("p1 ahead" if o == "p1first" else "p2 ahead")
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); seeds = [int(s) for s in sys.argv[2:]]
    entries = [(p, i, e) for p in ("readings", "control", "complement") for i, e in enumerate(d[p]) if e["seed"] in seeds]
    cover = {(p, i): 0 for p, i, _ in entries}; bad = []
    for s in seeds:
        for mean, sep, o0, o1 in RUNS:
            for c, o in (("c1_0", o0), ("c1_1", o1)):
                hit = [(p, i, e) for p, i, e in entries if e["seed"] == s and e["cell"] == c and e["mean_us"] == mean
                       and e["sep_us"] == sep and e["order"] == label(sep, o)]
                if len(hit) != 1:
                    bad.append(("run covers %d entries" % len(hit), s, c, mean, sep, o)); continue
                p, i, e = hit[0]; cover[(p, i)] += 1
                if ns(e["dates_p1_p2_us"]) != ns(times(mean, sep, o)):
                    bad.append(("date mismatch", s, c, mean, sep, o, e["dates_p1_p2_us"], times(mean, sep, o)))
    unc = [k for k, v in cover.items() if v != 1]
    per = {s: sum(1 for _, _, e in entries if e["seed"] == s) for s in seeds}
    print(json.dumps(dict(runs=len(RUNS) * len(seeds), entries=len(entries), per_seed=per, not_covered_once=unc, problems=bad)))
    sys.exit(1 if bad or unc else 0)
