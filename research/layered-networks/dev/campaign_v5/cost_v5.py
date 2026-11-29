"""Plan v5 expected campaign cost against the 280 core-h ceiling (YIELD_LOT_RULE_2.md §4). Development only.

  cost_v5.py STATUS_DIR

The formula is yield_lot.expected_cost's (YIELD_LOT_RULE_2.md §4), with one change made by plan v5: the noisy rounds
run on every K0-eligible instance under the frozen eligibility, so the rate is p_g (the yield lot's point eligible
rate under that eligibility), not r3_g:
  per instance = gate + D + N0 + p_g x 3 x noisy;  d4_extra = (N // 6) x d4;  controls = U + the duplicate's N0.
Two sets of per-step costs (CPU-min):
- RULE: plan_split.COST (plan_split.py:27-31), the constants the yield-lot rule used;
- MEASURED: means over rehearsal 1's status.json files (cpu_s / 60 per step), in STATUS_DIR as K<nn>_<instance>.status.json,
  and the U and duplicate cpu_s of its RESULT.json files (K<nn>_RESULT.json). Steps with no rehearsal-1 measure fall
  back to RULE and are flagged.
"""
import glob
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import plan_split as PS  # noqa: E402

N = dict(NOT1=60, ANDOR3=32, XOR3=53)
P_ELIG = dict(NOT1=(8, 8), ANDOR3=(19, 24), XOR3=(13, 24))      # yield lot, frozen eligibility (XOR3: v5)
D4_SOLO = {"XOR3_88529", "ANDOR3_70229", "NOT1_49661"}         # rehearsal 1's D4 solo-scan seeds (PLAN.json)


def measured(sdir):
    by = {}
    for f in sorted(glob.glob(str(Path(sdir) / "K*_*.status.json"))):
        name = Path(f).name.split("_", 1)[1].replace(".status.json", "")
        g = name.split("_")[0]
        st = json.loads(Path(f).read_text())["steps"]
        for k, v in st.items():
            if v.get("status") != "done" or v.get("cpu_s") is None:
                continue
            kind = "noisy" if k in ("N1", "N2", "N3") else "D_solo" if (k == "D" and name in D4_SOLO) else k
            by.setdefault(g, {}).setdefault(kind, []).append(v["cpu_s"] / 60)
    for f in sorted(glob.glob(str(Path(sdir) / "K*_RESULT.json"))):
        r = json.loads(Path(f).read_text())
        for u in (r.get("controls") or {}).get("U", []):
            if u.get("cpu_s") is not None:
                by.setdefault(u["instance"].split("_")[0], {}).setdefault("U", []).append(u["cpu_s"] / 60)
        for d in r.get("remote_duplicates") or []:
            if d.get("cpu_s") is not None:
                by.setdefault(d["group"], {}).setdefault("dup", []).append(d["cpu_s"] / 60)
    return {g: {k: dict(mean=statistics.mean(v), n=len(v)) for k, v in d.items()} for g, d in by.items()}


def cost(g, c):
    k, n = P_ELIG[g]
    p = k / n
    per = c["gate"] + c["D"] + c["N0"] + p * 3 * c["noisy"]
    d4_extra = (N[g] // 6) * c["d4"]
    controls = c["U"] + c["dup"]
    return dict(per_instance_min=per, p_elig=p, instances_min=N[g] * per, d4_solo_min=d4_extra, controls_min=controls,
                total_h=(N[g] * per + d4_extra + controls) / 60, expected_eligible=N[g] * p)


def main(sdir):
    m = measured(sdir)
    out = {}
    for label in ("RULE", "MEASURED"):
        rows, flags = {}, []
        for g in N:
            r = PS.COST[g]
            if label == "RULE":
                c = dict(gate=r["gate"], D=r["D"], N0=r["N0"], noisy=r["noisy"], d4=r["d4"], U=r["N0"], dup=r["N0"])
            else:
                mg = m.get(g, {})
                get = lambda k, fb: (mg[k]["mean"], f"measured n={mg[k]['n']}") if k in mg else (fb, "RULE fallback")
                c, src = {}, {}
                c["gate"], src["gate"] = get("inverters", 0.0 if g == "ANDOR3" else r["gate"])
                c["D"], src["D"] = get("D", r["D"])
                c["N0"], src["N0"] = get("N0", r["N0"])
                c["noisy"], src["noisy"] = get("noisy", r["noisy"])
                da = mg.get("D_solo")
                c["d4"], src["d4"] = ((da["mean"] - c["D"], f"measured solo D - D, n={da['n']}") if da else (r["d4"], "RULE fallback"))
                c["U"], src["U"] = get("U", r["N0"])
                c["dup"], src["dup"] = get("dup", r["N0"])
                flags += [f"{g} {k}: {v}" for k, v in src.items() if v == "RULE fallback"]
                rows[g + "_sources"] = src
            rows[g] = dict(costs_min=c, **cost(g, c))
        rows["total_h"] = sum(rows[g]["total_h"] for g in N)
        rows["ceiling_h"] = 280.0
        rows["fallbacks"] = flags
        out[label] = rows
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
