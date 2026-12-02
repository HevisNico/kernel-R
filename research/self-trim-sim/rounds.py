"""One self-trimmed network round: extract (campaign's rule: extract, verify, drop the raw trace), then compare.

  rounds.py RUN_DIR SEALDIR SPEC [OTHER_RECORD.json] OUT.json

The comparison is compare_d2's against the self-trimmed seal (official verdict and the differences from the sealed
word, XOR3 dates first by arrival_bound) and, given OTHER_RECORD (the ideal-trim round with the same noise seed), the
equality of the trained words, tests and outputs observed in both runs. Development only.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))


def main(run_dir, sealdir, spec_path, *rest):
    import analysis
    import arrival_bound
    import campaign
    import compare_d2
    import report_v5
    import seal as sealmod
    import spec as specmod
    import trace_extract
    other, out = (rest[0], rest[1]) if len(rest) == 2 else (None, rest[0])
    run = Path(run_dir)
    ex = None
    if (run / "trace.raw").exists():
        if not (run / "extract" / "extract.json").exists():
            trace_extract.extract(run)
        ok, why = campaign.verify_extract(run)
        ex = dict(ok=ok, why=why)
        if ok:
            campaign.drop(run)
    rec = json.loads((run / "noisy_record.json").read_text())
    pred = sealmod.load(sealdir, rec["tag"], rec["seed"])
    st = rec.get("status")
    rg = report_v5.ranges_of(pred)
    oor = arrival_bound.check_record(rec, rg)["premise_violated"] if rg is not None else None
    off = compare_d2.compare(sealdir, spec_path, run / "noisy_record.json", "auto")
    s = specmod.load(spec_path)
    obs = compare_d2.observed(s, rec)
    diffs = compare_d2.differences(pred["prediction"], obs) if pred["prediction"] is not None and st == "done" else None
    res = dict(run=run.name, status=st, stopped_by_check=analysis.own_check(st), noise_seed=rec.get("noise_seed"),
               out_of_range=oor, official_verdict=off["verdict"], differences=diffs, extract=ex,
               wall_s=(rec.get("cost") or {}).get("wall_s"))
    if other:
        o = json.loads(Path(other).read_text())
        oo = compare_d2.observed(s, o)
        res["vs_ideal_trim_round"] = dict(noise_seed_equal=o.get("noise_seed") == rec.get("noise_seed"),
                                          words_equal=obs.get("words") == oo.get("words"),
                                          outputs_equal=obs.get("outputs") == oo.get("outputs"),
                                          observed_equal=obs == oo)
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "differences"}, indent=1, default=str),
          "differences:", None if diffs is None else len(diffs))


if __name__ == "__main__":
    main(*sys.argv[1:])
