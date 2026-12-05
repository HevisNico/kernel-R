"""Analysis of the race-order campaign: the only script that computes its verdicts.

  analyze_campaign.py DRAW.json ROOT       ROOT holds calib/SEED/CALIB.json and runs/SEED/{verify,truth}.txt

Order of work (blindness): (1) every VERIFY line of every eligible instance is classified by the frozen verifier and
the classes are written to ROOT/CLASSES.json; (2) only then are the TRUTH lines read and compared.

Accounting: every planned run (8 owner runs and 1 control run per eligible instance) ends in exactly one bin:
  counted        its story is "tie" or "X_wins_late_loser" (owner runs); expected class TIE or LATE_X;
                 correct if the class equals the expected class, otherwise an error (no tolerance);
  out of count   any other story (X_wins_loser_air, incomplete, and_miss), with its story and its class;
  not completed  no VERIFY / TRUTH line (a .failed file gives its cause).
Control run (n = 9, no owner): expected WIN_X if its story is X_wins_loser_air, TIE if its story is tie; any other
story is out of count. Any output LATE_A or LATE_B refutes the control, whatever its story (incomplete included).

Also reported: every calibration scan that left its narrow search interval for the wide one (per instance, per
scan, and the total); a fallback changes the calibration's duration, not its result. Every transition zone
(a non-monotonic stretch of a calibration scan, allowed within calib_order.py's limits), per instance and the
distribution of their widths.

Verdicts:
  main claim     REFUTED if any counted owner run has an error, whatever the counts reached;
                 otherwise CONFIRMED if at least MIN_INSTANCES eligible instances have both a counted tie and a
                 counted late loser, at least MIN_TIES counted ties and at least MIN_LATE counted late losers;
                 otherwise NOT REACHED.
  control        REFUTED if any counted control run has an error or any control output is LATE_A / LATE_B;
                 otherwise PASSED (with its number of counted runs).
"""
import json
import sys
from pathlib import Path

import verify_blind

MIN_INSTANCES, MIN_TIES, MIN_LATE = 20, 60, 80
OWNER_RUNS, CONTROL_RUN = range(1, 9), 9


def lines(path, tag):
    out = {}
    if path.exists():
        for l in path.read_text().splitlines():
            if l.startswith(tag + " "):
                name = l.split()[1]
                assert name not in out, f"duplicate {tag} line for {name}"
                out[name] = l
    return out


def expected_owner(story):
    if story == "tie":
        return "TIE"
    if story in ("A_wins_late_loser", "B_wins_late_loser"):
        return "LATE_" + story[0]
    return None


def expected_control(story):
    if story == "tie":
        return "TIE"
    if story in ("A_wins_loser_air", "B_wins_loser_air"):
        return "WIN_" + story[0]
    return None


def main(draw_path, root):
    root = Path(root)
    draw = json.loads(Path(draw_path).read_text())
    seeds = draw["seeds"]
    calib = {}
    for s in seeds:
        p = root / "calib" / str(s) / "CALIB.json"
        calib[s] = json.loads(p.read_text()) if p.exists() else None
    eligible = [s for s in seeds if calib[s] and calib[s]["eligible"] is True]

    # (1) classification, from the VERIFY lines only
    classes = {}
    for s in eligible:
        for name, l in lines(root / "runs" / str(s) / "verify.txt", "VERIFY").items():
            classes[name] = verify_blind.classify(verify_blind.parse(l)[1])
    (root / "CLASSES.json").write_text(json.dumps(classes, indent=1, sort_keys=True))

    # (2) comparison with the reference traces
    runs, per_inst = [], {}
    for s in eligible:
        truth = {n: json.loads(l.split(" ", 2)[2]) for n, l in lines(root / "runs" / str(s) / "truth.txt", "TRUTH").items()}
        inst = dict(ties=0, late=0, errors=0)
        for n in list(OWNER_RUNS) + [CONTROL_RUN]:
            name = f"o{s}_{n}"
            kind = "owner" if n != CONTROL_RUN else "control"
            rec = dict(seed=s, n=n, name=name, kind=kind)
            if name not in classes or name not in truth:
                f = root / "runs" / str(s) / f"{n}.failed"
                rec.update(bin="not completed", cause=f.read_text().splitlines()[0] if f.exists() else "no output")
            else:
                story, cls = truth[name]["story"], classes[name]
                exp = expected_owner(story) if kind == "owner" else expected_control(story)
                rec.update(story=story, cls=cls, expected=exp,
                           fakepid=truth[name].get("fakepid"), fakepid_seen=truth[name].get("fakepid_seen"),
                           shim_warning=truth[name].get("shim_warning"))
                if exp is None:
                    rec["bin"] = "out of count"
                else:
                    rec["bin"] = "counted"
                    rec["correct"] = cls == exp
                    if kind == "owner":
                        inst["ties" if story == "tie" else "late"] += 1
                        inst["errors"] += not rec["correct"]
                if kind == "control":
                    rec["late_output"] = cls in ("LATE_A", "LATE_B")
            runs.append(rec)
        per_inst[s] = inst

    owner = [r for r in runs if r["kind"] == "owner"]
    control = [r for r in runs if r["kind"] == "control"]
    cnt = [r for r in owner if r["bin"] == "counted"]
    errors = [r["name"] for r in cnt if not r["correct"]]
    ties = sum(r["story"] == "tie" for r in cnt)
    late = len(cnt) - ties
    both = [s for s in eligible if per_inst[s]["ties"] > 0 and per_inst[s]["late"] > 0]
    if errors:
        main_v = "REFUTED"
    elif len(both) >= MIN_INSTANCES and ties >= MIN_TIES and late >= MIN_LATE:
        main_v = "CONFIRMED"
    else:
        main_v = "NOT REACHED"
    c_cnt = [r for r in control if r["bin"] == "counted"]
    c_err = [r["name"] for r in c_cnt if not r["correct"]]
    c_late = [r["name"] for r in control if r.get("late_output")]
    control_v = "REFUTED" if c_err or c_late else "PASSED"
    fakepid_bad = [r["name"] for r in runs if "story" in r and (r["fakepid_seen"] != r["fakepid"] or r["shim_warning"])]

    res = dict(
        format="order-campaign-results/1",
        instances=dict(drawn=len(seeds), eligible=len(eligible), with_both_stories=len(both),
                       not_eligible={str(s): calib[s]["cause"] for s in seeds if calib[s] and calib[s]["eligible"] is False},
                       software_failure={str(s): calib[s]["cause"] for s in seeds if calib[s] and calib[s]["eligible"] is None},
                       not_calibrated=[s for s in seeds if calib[s] is None]),
        main=dict(verdict=main_v, counted=len(cnt), ties=ties, late=late, errors=errors,
                  thresholds=dict(instances=MIN_INSTANCES, ties=MIN_TIES, late=MIN_LATE),
                  out_of_count={st: sum(r.get("story") == st for r in owner if r["bin"] == "out of count")
                                for st in sorted({r.get("story") for r in owner if r["bin"] == "out of count"})},
                  out_of_count_classes={r["name"]: [r["story"], r["cls"]] for r in owner if r["bin"] == "out of count"},
                  not_completed={r["name"]: r["cause"] for r in owner if r["bin"] == "not completed"}),
        control=dict(verdict=control_v, counted=len(c_cnt), errors=c_err, late_outputs=c_late,
                     stories={st: sum(r.get("story") == st for r in control) for st in sorted({r.get("story") for r in control if "story" in r})},
                     out_of_count_classes={r["name"]: [r["story"], r["cls"]] for r in control if r["bin"] == "out of count"},
                     not_completed={r["name"]: r["cause"] for r in control if r["bin"] == "not completed"}),
        fallbacks=dict(instances_with_fallback={str(s): calib[s].get("fallbacks", []) for s in seeds
                                                if calib[s] and calib[s].get("fallbacks")},
                       by_scan={t: sum(t in (calib[s] or {}).get("fallbacks", []) for s in seeds)
                                for t in sorted({t for s in seeds if calib[s] for t in calib[s].get("fallbacks", [])})},
                       total=sum(len((calib[s] or {}).get("fallbacks", [])) for s in seeds)),
        transition_zones=dict(by_instance={str(s): calib[s].get("zones", {}) for s in seeds
                                           if calib[s] and calib[s].get("zones")},
                              widths_uV=sorted(round(w * 1e6, 2) for s in seeds if calib[s]
                                               for w in calib[s].get("zones", {}).values())),
        planned_runs=9 * len(eligible), accounted_runs=len(runs),
        fakepid_mismatch=fakepid_bad,
        per_instance={str(s): per_inst[s] for s in eligible},
        runs=runs,
    )
    assert res["planned_runs"] == res["accounted_runs"]
    (root / "RESULTS.json").write_text(json.dumps(res, indent=1))
    i = res["instances"]
    print(f"instances: {i['drawn']} drawn, {i['eligible']} eligible, {i['with_both_stories']} with both stories")
    print(f"main: {main_v}  counted {len(cnt)} (ties {ties}, late losers {late}), errors {len(errors)} {errors}")
    print(f"control: {control_v}  counted {len(c_cnt)}, errors {c_err}, LATE outputs {c_late}")
    fb = res["fallbacks"]
    print(f"calibration fallbacks to the wide interval: {fb['total']} scans in {len(fb['instances_with_fallback'])} instances {fb['by_scan']}")
    tz = res["transition_zones"]
    print(f"transition zones (non-monotonic, allowed): {len(tz['widths_uV'])} in {len(tz['by_instance'])} instances, widths uV {tz['widths_uV']}")
    if fakepid_bad:
        print("FAKEPID mismatch or shim warning:", fakepid_bad)
    return res


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
