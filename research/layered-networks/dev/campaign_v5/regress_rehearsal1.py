"""Rehearsal-1 regression of arrival_bound.py (plan v5, step 1, item 9, timing part). Development only.

  regress_rehearsal1.py EXTRACT OUT.json

EXTRACT holds, per root, the files taken by name from the evidence/combined-rehearsal-K<nn> branches (read-only):
K<nn>/<instance>/inv/inverter_gate.json, D/prediction.json, N<n>/noisy_record.json. A duplicate (DUPX_*) has no inv/
or D/ of its own and uses its original's (the same seed and deck).

Per instance: the pre-network inverter latches, bound (a), the sealed first-layer ranges, the inverters near a grid
step, and per network round bound (b) (arrival dates only) and then the symbol column against the sealed word.
Also the step-0 figures: the largest |network latch - pre-network latch| over every fired inverter and slot, and the
guard max(50, 5 x that), separately for N0 (noiseless) and for the noisy rounds. Not covered here: items 1 and 2 (the first-F margin clause), so the expected "27735 and
88529 ineligible, no claim" cannot be checked yet.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402
import spec as specmod  # noqa: E402

ORIGINAL = {"DUPX_XOR3_27735": ("K03", "XOR3_27735")}


def main(extract, out):
    ex = Path(extract)
    s = specmod.load(HERE / "specs" / "xor3.json")
    res, worst = [], {"N0": (F(0), None), "noisy": (F(0), None)}
    for root in sorted(p for p in ex.iterdir() if p.is_dir()):
        for inst in sorted(p for p in root.iterdir() if p.is_dir() and "XOR3" in p.name):
            src = ex.joinpath(*ORIGINAL[inst.name]) if inst.name in ORIGINAL else inst
            L = A.inverter_latches(json.loads((src / "inv" / "inverter_gate.json").read_text()))
            pred = json.loads((src / "D" / "prediction.json").read_text())
            words = (pred.get("prediction") or {}).get("words") or {}
            el, rows_a = A.bound_a(L)
            rg = A.first_layer_ranges(s, L)
            rounds = []
            for nd in sorted(inst.glob("N[0-9]")):
                rec = json.loads((nd / "noisy_record.json").read_text())
                b = A.check_record(rec, rg)                      # dates first, no symbol read
                gaps = A.inverter_latch_gaps(rec, L)
                lv = "N0" if nd.name == "N0" else "noisy"
                for g in gaps:
                    if abs(F(g["gap_ns"])) > worst[lv][0]:
                        worst[lv] = (abs(F(g["gap_ns"])), f"{inst.name} {nd.name} slot {g['slot']} {g['inverter']}")
                sy = A.symbols(rec, words)
                rounds.append(dict(round=nd.name, premise_violated=b["premise_violated"], arrivals=b["arrivals"],
                                   outside=b["outside"], skew_slots_not_checked=len(b["skew_not_checked"]),
                                   max_abs_latch_gap_ns=str(max((abs(F(g["gap_ns"])) for g in gaps), default=0)),
                                   symbols_compared=sum(1 for x in sy if x["matches"] is not None),
                                   symbol_mismatches=[x for x in sy if x["matches"] is False]))
            res.append(dict(root=root.name, instance=inst.name, eligible_K0_sealed=pred["eligible_K0"],
                            latches_ns={n: str(l) for n, l in L.items()}, bound_a_eligible=el, bound_a=rows_a,
                            ranges=rg, near_step=A.near_step(L), rounds=rounds))
    summary = dict(instances=len(res),
                   max_abs_latch_gap_ns={k: dict(ns=str(v[0]), float_ns=float(v[0]), at=v[1],
                                                 guard_rule_ns=float(max(F(50), 5 * v[0]))) for k, v in worst.items()},
                   near_step=sorted(f"{r['instance']} {n}" for r in res if not r["instance"].startswith("DUPX")
                                    for n in r["near_step"]),
                   bound_a_ineligible=[r["instance"] for r in res if not r["bound_a_eligible"]],
                   premise_violated=[f"{r['instance']} {x['round']}" for r in res for x in r["rounds"]
                                     if x["premise_violated"]])
    Path(out).write_text(json.dumps(dict(summary=summary, instances=res), indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
