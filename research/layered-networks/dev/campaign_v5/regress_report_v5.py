"""Rehearsal-1 run of stage_d7 + report_v5 (development only).

  regress_report_v5.py EXTRACT OUT.json

EXTRACT/<instance>/ holds D/record.json, D/prediction.json (as sealed in rehearsal 1, without v5), inv/inverter_gate.json
and N<n>/noisy_record.json, read-only from evidence/combined-rehearsal-K<nn>. Each prediction is augmented with
stage_d7.fields in memory (nothing is written into EXTRACT), then reported. Rehearsal 1 ran under the old rule
(N1-N3 only with room_K3), so a v5-designated instance without noisy rounds shows them "not started".
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import report_v5 as R  # noqa: E402
import spec as specmod  # noqa: E402
import stage_d7  # noqa: E402


def main(extract, out):
    s = specmod.load(HERE / "specs" / "xor3.json")
    reps = []
    for d in sorted(p for p in Path(extract).iterdir() if p.is_dir() and p.name.startswith("XOR3_")):
        pred = json.loads((d / "D" / "prediction.json").read_text())
        pred.pop("v5", None)
        pred["v5"] = stage_d7.js(stage_d7.fields(s, json.loads((d / "D" / "record.json").read_text()), pred,
                                                 json.loads((d / "inv" / "inverter_gate.json").read_text())))
        reps.append(R.instance_report(d.name, pred, d))
    res = dict(noise=R.noise_counts(reps), measures_eligible_only=R.measures(reps, True),
               measures_all_xor3=R.measures(reps, False), instances=reps)
    Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "instances"}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
