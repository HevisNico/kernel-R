"""m_cal per XOR3 cell (PLAN_STEP2.md section 2): (2.4 us + 20 us) - (stage-D latch of the third read, from slot 2's T), in ns.
Undefined if the slot-2 read is not a two-port read or is not F."""
import json, sys
from pathlib import Path
out = {}
for d in sys.argv[1:]:
    d = Path(d)
    rec = json.loads((d / "D" / "record.json").read_text())
    pred = json.loads((d / "D" / "prediction.json").read_text())
    s2 = rec["slots"][2]
    T = s2["T"]
    cells = {}
    for r in s2["reads"]:
        c = f"c{r['layer']}_{r['index']}"
        if c not in ("c1_0", "c1_1"):
            continue
        two = all(a is not None for a in r["arrivals"])
        F = r["emission"] is not None
        x = dict(kind=s2["kind"], T=T, arrivals_from_T_ns=[None if a is None else a - T for a in r["arrivals"]],
                 symbol="F" if F else "s", latch_from_T_ns=None if r["latch"] is None else r["latch"] - T)
        if two and F and all(a - T == 2400 for a in r["arrivals"]):
            x["m_cal_ns"] = 22400 - (r["latch"] - T)
        else:
            x["m_cal_ns"] = "undefined"
            x["why"] = ("not a two-port read" if not two else "not F" if not F else "arrivals not 2.4/2.4 us")
        cells[c] = x
    out[d.name] = dict(status=rec["status"], eligible_K0=pred.get("eligible_K0"), room_K3=pred.get("room_K3"),
                       testError_rule=pred.get("testError_rule"), slot2_kind=s2["kind"], cells=cells)
print(json.dumps(out, indent=1))
