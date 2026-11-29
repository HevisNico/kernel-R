"""Plan v5 XOR3 eligibility on the known lots, and the full rule on the retained seeds. Development only.

  regress_eligibility.py EXTRACT OUT.json [KEEP_SEEDS_COMMA]

EXTRACT/<lot>/XOR3_<seed>/{D/record.json, D/prediction.json, inv/inverter_gate.json}, taken by name (read-only) from:
yield = evidence/yield-lot-K01..K12 dev/yield_lot/results/K<nn>/; step3 = research/xor-step3-helper-H<n>
dev/xor_step3/calib_H<n>/; reh1 = evidence/combined-rehearsal-K<nn> out_K<nn>/.
Writes, per lot, the eligible seeds, the anomalies and the off-schedule reasons. With KEEP_SEEDS (of the yield lot),
it also writes the full rule (possible schedules, separations, the frozen variant's call) with the minimum F margin.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import eligibility_v5 as E  # noqa: E402


def main(extract, out, keep=None):
    res = {}
    for lot in sorted(p for p in Path(extract).iterdir() if p.is_dir()):
        rows = []
        for d in sorted(lot.glob("XOR3_*")):
            el = E.xor3_eligibility(*E.load(d))
            rows.append(dict(seed=int(d.name.split("_")[1]), eligible=el["eligible"], anomaly=el["anomaly"],
                             why=el["why"], cells={c: {k: v[k] for k in ("first_F_margin_ns", "lesson_min_ns", "min_ns")}
                                                   for c, v in el["cells"].items()}))
        res[lot.name] = dict(n=len(rows), eligible=[r["seed"] for r in rows if r["eligible"]],
                             anomalies=[r["seed"] for r in rows if r["anomaly"]],
                             off_schedule=[r["seed"] for r in rows if any("not [2400" in w or "emission" in w for w in r["why"])],
                             rows=rows)
    if keep:
        full = []
        for s in keep.split(","):
            fr = E.full_rule(E.xor3_eligibility(*E.load(Path(extract) / "yield" / f"XOR3_{s}")))
            full.append(dict(seed=int(s), **fr))
        sch = [(x["seed"], c, y) for x in full for c, v in x["cells"].items() for y in v["schedules"]]
        res["full_rule"] = dict(kept=len(full), eligible=sum(x["ok"] for x in full),
                                two_schedules=sorted(f"{x['seed']} {c}" for x in full for c, v in x["cells"].items()
                                                     if len(v["schedules"]) > 1),
                                max_sep_ns=max(y["sep_ns"] for _, _, y in sch),
                                smallest_e=min(((y["e_ns"], f"{s} {c} sep {y['sep_ns']}") for s, c, y in sch)),
                                rows=full)
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: {x: v[x] for x in v if x != "rows"} for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
