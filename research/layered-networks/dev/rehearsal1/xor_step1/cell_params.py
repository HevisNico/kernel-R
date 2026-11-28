"""XOR step 1: the pre-network quantities of the four cells, from each instance's D/fit_d.json and D/record.json, unchanged
(fractions evaluated to floats beside their exact text). cell_params.py INST_ROOT OUT.json"""
import json, sys
from fractions import Fraction
from pathlib import Path
R = Path(sys.argv[1])
CELLS = {"XOR3_27735": ("c1_0", "c1_1"), "XOR3_88529": ("c1_1", "c1_0")}
def num(x):
    return float(Fraction(x)) if isinstance(x, str) and "/" in x else x
out = {}
for inst, cells in CELLS.items():
    fit = {c["cell"]: c for c in json.loads((R / inst / "D" / "fit_d.json").read_text())["cells"]}
    rec = json.loads((R / inst / "D" / "record.json").read_text())
    for c in cells:
        f = fit[c]
        row = dict(instance=inst, cell=c, role="refuted" if c == cells[0] else "witness", gate=f["gate"],
                   anchors=f["anchors"], D_mV={k: num(v) for k, v in f["D_mV"].items()},
                   sensitivity={k: num(v) for k, v in f["sensitivity"].items()},
                   drift_V={k: num(v) for k, v in f["drift_V"].items()}, settled_writes=f["settled_writes"],
                   maxWrites=f["maxWrites"],
                   min_slack={K: f["verdicts"][K]["min_slack"] for K in ("K0", "K3")},
                   trainError={K: f["budgets"][K]["trainError"] for K in ("K0", "K3")}, stageD_slots=[])
        for k, s in enumerate(rec["slots"][:3]):
            r = [x for x in s["reads"] if f"c{x['layer']}_{x['index']}" == c][0]
            row["stageD_slots"].append(dict(slot=k, arrivals_from_T_us=[None if a is None else (a - s["T"]) / 1000 for a in r["arrivals"]],
                                            latch_from_T_us=None if r["latch"] is None else (r["latch"] - s["T"]) / 1000,
                                            u_mV=[u * 1e3 for u in s["u"][c]], du_mV=(s["u"][c][0] - s["u"][c][1]) * 1e3))
        out[f"{inst} {c}"] = row
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n")
for k, r in out.items():
    ms = r["min_slack"]["K0"]
    print(k, r["role"], "anch", r["anchors"], "D_mV", {a: round(b, 4) for a, b in r["D_mV"].items()},
          "sens", {a: round(b, 1) for a, b in r["sensitivity"].items()}, "drift_uV", {a: round(b * 1e6, 3) for a, b in r["drift_V"].items()})
    print("   K0 slack:", {a: b for a, b in ms.items() if not a.startswith("rail")})
    print("   D slots:", [(s["latch_from_T_us"], [round(u, 4) for u in s["u_mV"]], round(s["du_mV"], 4)) for s in r["stageD_slots"]])
