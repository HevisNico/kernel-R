"""The before/after table of one trimmed instance (development only): measured facts, read from the files.

  pilot.py INSTANCE_DIR [PUBLISHED_RUNS_DIR]

INSTANCE_DIR holds untrimmed/ (V5/prediction.json), trimmed/ (TRIMS.json, V5/prediction.json, and the runs N0..N3
with their comparison files cmp_N*.json, if any). PUBLISHED_RUNS_DIR holds the published untrimmed comparisons
(cmp_N*.json, compare_d2 against the published seal). Writes INSTANCE_DIR/PILOT.json.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trimsim  # noqa: E402


def load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def cells_of(pred):
    return {c["cell"]: c for c in pred["cells"]}


def v5_margins(pred):
    e = (pred.get("v5") or {}).get("eligibility") or {}
    return dict(eligible=e.get("eligible"), why=e.get("why"),
                cells={c: dict(min_ns=v.get("min_ns"), first_F_margin_ns=v.get("first_F_margin_ns"), ok=v.get("ok"))
                       for c, v in (e.get("cells") or {}).items()})


def main(idir, pubruns=None):
    idir = Path(idir)
    before = load(idir / "untrimmed" / "V5" / "prediction.json")
    after = load(idir / "trimmed" / "V5" / "prediction.json")
    trims = load(idir / "trimmed" / "TRIMS.json")
    cb, ca = cells_of(before), cells_of(after)
    rows = {}
    for c, tc in trims["cells"].items():
        b, a = cb[c], ca[c]
        row = dict(gate=tc["gate"], groups=[], ports={})
        for g in tc["groups"]:
            gk = str(g["group"])
            pb = {K: trimsim.phases(trimsim.lean(b["lean_cell"][K]))[gk] for K in ("K0", "K3")} if b["measured"] else None
            pa = {K: trimsim.phases(trimsim.lean(a["lean_cell"][K]))[gk] for K in ("K0", "K3")} if a["measured"] else None
            row["groups"].append(dict(
                group=g["group"], target=g["target"], target_rule=g["target_rule"], t=g["t"], split=g.get("split"),
                split_rule=g.get("split_rule"), predicted_new_stop=g["new_stop"],
                before=dict(stop=pb["K3"]["stop"], step=pb["K3"]["step"], phi=pb["K3"]["phi"],
                            E_K0=b["lean_cell"]["K0"]["trainError"], E_K3=b["lean_cell"]["K3"]["trainError"]) if pb else None,
                after=dict(stop=pa["K3"]["stop"], step=pa["K3"]["step"], phi=pa["K3"]["phi"],
                           E_K0=a["lean_cell"]["K0"]["trainError"], E_K3=a["lean_cell"]["K3"]["trainError"]) if pa else None,
                word_before=before["stage_d_observed_not_a_prediction"]["words"].get(f"{c[1]}/{c[3]}/{gk}"),
                word_after=after["stage_d_observed_not_a_prediction"]["words"].get(f"{c[1]}/{c[3]}/{gk}")))
        probe = trims["probe"]["rounds"][-1]
        for p, x in tc["ports"].items():
            k = f"{c}/{p}"
            row["ports"][p] = dict(tau=x["tau"], du0_wanted_mV=round(x["du0_V"] * 1e3, 6),
                                   du0_achieved_mV=round(probe["du0_achieved_V"][k] * 1e3, 6),
                                   G=probe["G"].get(k), vinit_offset_mV=round(probe["vinit_offset_V"][k] * 1e3, 6))
        row["verdicts"] = {w: {K: dict(ok=p[K]["ok"], failing=p[K]["failing"]) if p["measured"] else "not measured"
                               for K in ("K0", "K3")} for w, p in (("before", b), ("after", a))}
        row["lean_prediction_after_K3"] = tc["lean_prediction"]["K3"]["valid"]
        rows[c] = row
    out = dict(instance=f"{trims['tag']}_{trims['seed']}",
               eligible_K0=dict(before=before["eligible_K0"], after=after["eligible_K0"]),
               room_K3=dict(before=before["room_K3"], after=after["room_K3"]),
               inverter_gate=dict(before=[before["inverter_gate"]["K0"], before["inverter_gate"]["K3"]],
                                  after=[after["inverter_gate"]["K0"], after["inverter_gate"]["K3"]]),
               v5=dict(before=v5_margins(before), after=v5_margins(after)),
               kernel_agrees=dict(before=before["kernel"]["agrees"], after=after["kernel"]["agrees"]),
               probe=dict(base_u0_equals_record=trims["probe"]["base_u0_equals_record"],
                          corrected=trims["probe"]["corrected"]),
               cells=rows, runs={})
    for n in ("N0", "N1", "N2", "N3"):
        t = load(idir / "trimmed" / f"cmp_{n}.json")
        p = load(Path(pubruns) / f"cmp_{n}.json") if pubruns else None
        if t or p:
            out["runs"][n] = {w: None if x is None else dict(
                status=x["status"], noise_seed=x["noise_seed"], official_verdict=x["official_verdict"],
                differs_from_sealed_word=x["against_sealed_word"]["differs"],
                differences=x["against_sealed_word"]["differences"]) for w, x in (("trimmed", t), ("published_untrimmed", p))}
    (idir / "PILOT.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=str))


def cmp(sealdir, spec_path, record, out):
    """One run against one seal: compare_d2's own verdict (official: it says "observed only" when the prediction
    does not apply), and the differences from the sealed word whatever `applies` says (compare_d2's observed and
    differences, as REPORT.md counts runs that "differ from the word sealed without noise")."""
    sys.path.insert(0, str(trimsim.LN))
    import compare_d2
    import seal as sealmod
    import spec as specmod
    off = compare_d2.compare(sealdir, spec_path, record, "auto")
    rec = json.loads(Path(record).read_text())
    pred = sealmod.load(sealdir, rec["tag"], rec["seed"])
    s = specmod.load(spec_path)
    diffs = compare_d2.differences(pred["prediction"], compare_d2.observed(s, rec)) \
        if pred["prediction"] is not None and rec.get("status") == "done" else None
    r = dict(record=Path(record).parent.name, status=rec.get("status"), noise_seed=rec.get("noise_seed"),
             official_verdict=off["verdict"], official_why=off.get("why"),
             official_differences=off.get("differences"),
             against_sealed_word=dict(differs=None if diffs is None else bool(diffs), differences=diffs))
    Path(out).write_text(json.dumps(r, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: v for k, v in r.items() if k != "official_differences"}, indent=1, default=str))


if __name__ == "__main__":
    if sys.argv[1:2] == ["cmp"]:
        cmp(*sys.argv[2:])
    else:
        main(*sys.argv[1:])
