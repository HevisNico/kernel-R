"""m_cal per XOR3 two-port cell (PLAN_STEP2.md §2): m_cal = (2.4 us + 20 us) - (stage-D latch of the third read, from
slot 2's T), in integer ns. Undefined if slot 2's read of the cell is not a two-port read or not F.
  mcal.py RECORD.json [RECORD.json ...]"""
import json, sys
out = {}
for p in sys.argv[1:]:
    r = json.load(open(p)); s2 = r["slots"][2]; T = s2["T"]
    assert s2["kind"] == "lesson", s2["kind"]
    for c in ("c1_0", "c1_1"):
        x = [q for q in s2["reads"] if f"c{q['layer']}_{q['index']}" == c][0]
        two = all(a is not None for a in x["arrivals"]); F = x["emission"] is not None
        row = dict(seed=r["seed"], status=r["status"], cell=c, T=T, arrivals_from_T_ns=[None if a is None else a - T for a in x["arrivals"]],
                   symbol="F" if F else "s", latch_from_T_ns=None if x["latch"] is None else x["latch"] - T)
        row["m_cal_ns"] = 22400 - (x["latch"] - T) if (two and F) else "undefined"
        if not (two and F): row["why_undefined"] = "not a two-port read" if not two else "not F"
        out[f"XOR3_{r['seed']} {c}"] = row
print(json.dumps(out, indent=1))
