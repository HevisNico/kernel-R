"""Analysis of the race-order campaign: the only script that computes its verdicts.

  analyze_campaign.py ROOT     ROOT is filled by check_campaign.py: calib/SEED/, runs/SEED/, CHECKS.json; the drawn
                               seeds are taken from CHECKS.json (the draw verified from git), never from another file

CHECKS.json (PREDICTION.md §10): if "abort" is set, nothing is established and nothing else is computed. Instances
of the "removed" machines are taken out of the counts, but stay in the 5 % cap (their planned and not-completed runs
count, so a removal can never lift a verdict), and any refutation their runs hold is kept. "not_calibrated" gives the cause for instances without a calibration.

Order of work:
 (0) inventory of runs/SEED/ for every eligible instance: any file other than cfg_n.json, n.verify, n.seedcheck,
     n.truth, n.failed (n = 1..9), any .failed file next to a completed run, and any cfg_n.json that is not the
     instance's race.json with the run's story, is a procedure anomaly;
 (1) every n.verify is classified by the frozen verifier; the classes are written to ROOT/CLASSES.json and its
     SHA-256 printed;
 (2) the seed checks (n.seedcheck): the simulator must have received FAKEPID = 100 S + 60 + n, as an integer, with
     no preload warning; otherwise the run is not completed ("noise seed not applied");
 (3) only then are the TRUTH lines read.

Accounting: every planned run (8 owner runs and 1 control run per eligible instance) ends in exactly one bin:
  counted        owner run with story "tie" (expected TIE) or "X_wins_late_loser" (expected LATE_X); control run
                 with story "X_wins_loser_air" (expected WIN_X) or "tie" (expected TIE). Correct if the class equals
                 the expected class, otherwise an error (no tolerance);
  out of count   any other story (X_wins_loser_air for an owner run: the owner did not land the loser; incomplete;
                 and_miss), listed with its story and class;
  not completed  no output (a .failed file gives its cause), or the noise seed not applied.
Refutations that do not need the run to be counted:
  - owner run, story X_wins_loser_air, class naming the other cell as winner (LATE_Y or WIN_Y, Y != X): refutes
    the main claim;
  - a run not completed only because its noise seed was not applied still has a story and a class: a wrong class on
    a story that would be counted refutes (main claim or control), and it never counts toward the thresholds;
  - control run: any output LATE_A or LATE_B refutes the control, whatever its story and bin.
Also reported (report only; no effect on the verdicts): R's writes during the race, checked against the race history
(r_writes: on each of R's ports, the change of vstore between the start and the end of the race, in doses of the
instance's r_dose_mV (stage D), must be a whole number within DOSE_TOL of the count expected from the TRUTH race slots: one dose on port 1
for each slot where A's arrival reached R and R stayed silent, likewise port 2 for B; none in a slot where R fired),
and the largest gap between R's two arrivals in a slot (r_arrival_gap_max_tu); calibration fallbacks and transition zones; races where R fired with fewer than two arrivals
(flagged); interrupted writes (*.tmp, not an anomaly); cells or ports that fire at level 2 but not at level 1.
The largest change of a stored quantity during the verify reads of each noisy run, measured on the voltage across
each integrating capacitor (vstore = vmem minus the summing node), which does not carry the injected reference noise
that vmem itself carries (DEV_NOTES.md).

Verdicts:
  main claim  REFUTED if any refutation above concerns an owner run, whatever the counts reached;
              otherwise CONFIRMED if at least MIN_INSTANCES eligible instances have both a counted tie and a counted
              late loser, at least MIN_TIES counted ties, at least MIN_LATE counted late losers, at most
              MAX_NOT_COMPLETED of the planned runs of all eligible instances (removed machines included) not
              completed, no procedure anomaly (on instances that are not
              removed; a removed machine's anomalies are reported only), and no failure exposed by the
              regeneration (a run reported as not completed whose replay completed with a refuting class);
              otherwise NOT REACHED.
  control     REFUTED if any refutation above concerns the control run; otherwise PASSED (n counted).
If this script fails to run to its end, nothing is established.
"""
import hashlib
import json
import sys
from pathlib import Path

import verify_blind

MIN_INSTANCES, MIN_TIES, MIN_LATE, MAX_NOT_COMPLETED = 20, 60, 80, 0.05
DOSE_TOL = 0.25     # dose: R's writes during the race against the race history (report only)
OWNER_RUNS, CONTROL_RUN = range(1, 9), 9
ALL_RUNS = list(OWNER_RUNS) + [CONTROL_RUN]


def fakepid(seed, n):
    return 100 * seed + 60 + n


def expected(kind, story):
    if story == "tie":
        return "TIE"
    if kind == "owner" and story in ("A_wins_late_loser", "B_wins_late_loser"):
        return "LATE_" + story[0]
    if kind == "control" and story in ("A_wins_loser_air", "B_wins_loser_air"):
        return "WIN_" + story[0]
    return None


def wrong_winner(story, cls):
    """Owner run whose holder did not land the loser: a class that names the other cell as winner."""
    if story in ("A_wins_loser_air", "B_wins_loser_air"):
        other = "B" if story[0] == "A" else "A"
        return cls in (f"LATE_{other}", f"WIN_{other}")
    return False


def single_arrival_fire(truth):
    """A race slot where R fired with fewer than two arrivals routed to it."""
    return any(r["R"] is not None and len(r.get("r_arrivals", {})) < 2 for r in truth["race"])


def r_writes(truth, dose_mv):
    """R's writes during the race against the race history (dose_mv: R's dose from stage D, positive): None if they
    agree, otherwise what was found."""
    vs = truth.get("vstore") or {}
    if "start" not in vs or "after_race" not in vs:
        return dict(missing="vstore")
    exp = {"1": 0, "2": 0}
    for r in truth["race"]:
        if r["R"] is None:
            exp["1"] += r["A"] is not None
            exp["2"] += r["B"] is not None
    got = {p: (vs["start"][f"r{p}"] - vs["after_race"][f"r{p}"]) * 1e3 / dose_mv for p in "12"}
    if all(abs(got[p] - exp[p]) <= DOSE_TOL for p in "12"):
        return None
    return dict(expected_doses=exp, measured_doses={p: round(v, 3) for p, v in got.items()})


def r_arrival_gap(truth):
    """The largest gap (tu) between R's two arrivals in a race slot where both cells reached R, or None."""
    g = [abs(r["r_arrivals"]["a"] - r["r_arrivals"]["b"]) for r in truth["race"]
         if "a" in r.get("r_arrivals", {}) and "b" in r.get("r_arrivals", {})]
    return round(max(g), 4) if g else None


def level2_only(line):
    """Cells or ports that fire at level 2 (the harder level) but not at level 1: classed by the frozen verifier as
    it is, and reported."""
    _, r = verify_blind.parse(line)
    return [k for k, (f1, f2) in r.items() if f2 and not f1]


def main(root):
    root = Path(root)
    checks = json.loads((root / "CHECKS.json").read_text())
    if checks.get("abort"):
        print("ABORT:", checks["abort"], "- nothing is established", flush=True)
        (root / "RESULTS.json").write_text(json.dumps(dict(format="order-campaign-results/2", abort=checks["abort"])))
        return None
    seeds = checks["draw"]["seeds"]
    removed = set(checks.get("removed_seeds", []))
    exposed = checks.get("exposed", [])
    calib = {s: json.loads(p.read_text()) if (p := root / "calib" / str(s) / "CALIB.json").exists() else None
             for s in seeds}
    eligible = [s for s in seeds if calib[s] and calib[s]["eligible"] is True]

    # (0) inventory
    anomalies, removed_anomalies, interrupted, oddities = [], [], [], {}
    allowed = {f"cfg_{n}.json" for n in ALL_RUNS} | {f"{n}.{k}" for n in ALL_RUNS
                                                      for k in ("verify", "seedcheck", "truth", "failed")}
    for s in eligible:
        d = root / "runs" / str(s)
        if not d.exists():
            continue
        race = json.loads((root / "calib" / str(s) / "race.json").read_text())
        anom = anomalies if s not in removed else removed_anomalies
        for f in sorted(d.iterdir()):
            if f.name.endswith(".tmp"):
                interrupted.append(f"runs/{s}/{f.name}")
            elif f.name not in allowed:
                anom.append(f"runs/{s}/{f.name}: unexpected file")
        for n in ALL_RUNS:
            if (d / f"{n}.failed").exists() and any((d / f"{n}.{k}").exists() for k in ("verify", "seedcheck", "truth")):
                anom.append(f"runs/{s}/{n}: .failed next to a completed run")
            c = d / f"cfg_{n}.json"
            if c.exists() and json.loads(c.read_text()) != dict(race, story="late" if n != CONTROL_RUN else "none"):
                anom.append(f"runs/{s}/cfg_{n}.json: not the frozen race.json with the run's story")

    # (1) classification, from the VERIFY lines only
    classes = {}
    for s in eligible:
        for n in ALL_RUNS:
            f = root / "runs" / str(s) / f"{n}.verify"
            if f.exists():
                line = f.read_text().strip()
                name, r = verify_blind.parse(line)
                if name != f"o{s}_{n}":
                    (anomalies if s not in removed else removed_anomalies).append(f"runs/{s}/{n}.verify: run name {name}")
                classes[f"o{s}_{n}"] = verify_blind.classify(r)
                if level2_only(line):
                    oddities[f"o{s}_{n}"] = level2_only(line)
    ctext = json.dumps(classes, indent=1, sort_keys=True)
    (root / "CLASSES.json").write_text(ctext)
    print("CLASSES.json sha256", hashlib.sha256(ctext.encode()).hexdigest(), flush=True)

    # (2) seed checks, before any TRUTH line
    seed_ok = {}
    for s in eligible:
        for n in ALL_RUNS:
            f = root / "runs" / str(s) / f"{n}.seedcheck"
            if f.exists():
                sc = json.loads(f.read_text())
                seen = sc.get("fakepid_seen")
                seed_ok[f"o{s}_{n}"] = (type(seen) is int and seen == fakepid(s, n) and not sc.get("shim_warning"))

    # (3) comparison with the reference traces
    runs, per_inst = [], {}
    for s in eligible:
        d = root / "runs" / str(s)
        inst = dict(ties=0, late=0)
        for n in ALL_RUNS:
            name, kind = f"o{s}_{n}", ("owner" if n != CONTROL_RUN else "control")
            rec = dict(seed=s, n=n, name=name, kind=kind, refutes=False, removed=s in removed)
            tf = d / f"{n}.truth"
            if name not in classes or name not in seed_ok or not tf.exists():
                f = d / f"{n}.failed"
                rec.update(bin="not completed", cause=f.read_text().splitlines()[0] if f.exists() else "no output")
                runs.append(rec)
                continue
            truth = json.loads(tf.read_text().strip().split(" ", 2)[2])
            story, cls = truth["story"], classes[name]
            exp = expected(kind, story)
            vs = truth.get("vstore")
            rec.update(story=story, cls=cls, expected=exp, single_arrival_fire=single_arrival_fire(truth),
                       r_writes=r_writes(truth, calib[s]["r_dose_mV"]), r_arrival_gap_tu=r_arrival_gap(truth),
                       verify_store_change_uV=None if vs is None else
                       round(1e6 * max(abs(vs["end"][k] - vs["before_verify"][k]) for k in vs["end"]), 3))
            if exp is not None and cls != exp:
                rec["refutes"] = True
            if kind == "owner" and wrong_winner(story, cls):
                rec["refutes"] = True
            if kind == "control" and cls in ("LATE_A", "LATE_B"):
                rec["refutes"] = True
            if not seed_ok[name]:
                rec.update(bin="not completed", cause="noise seed not applied")
            elif exp is None:
                rec["bin"] = "out of count"
            else:
                rec["bin"] = "counted"
                if kind == "owner":
                    inst["ties" if story == "tie" else "late"] += 1
            runs.append(rec)
        per_inst[s] = inst

    owner = [r for r in runs if r["kind"] == "owner"]
    control = [r for r in runs if r["kind"] == "control"]
    kept = [r for r in runs if not r["removed"]]
    # the 5 % cap counts every eligible instance, removed machines included, so a removal never lifts a verdict
    cnt = [r for r in owner if r["bin"] == "counted" and not r["removed"]]
    ties = sum(r["story"] == "tie" for r in cnt)
    late = len(cnt) - ties
    both = [s for s in eligible if s not in removed and per_inst[s]["ties"] > 0 and per_inst[s]["late"] > 0]
    planned = len(ALL_RUNS) * len([s for s in eligible if s not in removed])
    planned_all = len(ALL_RUNS) * len(eligible)
    not_completed = [r for r in kept if r["bin"] == "not completed"]
    not_completed_all = [r for r in runs if r["bin"] == "not completed"]
    m_ref = [r["name"] for r in owner if r["refutes"]]
    c_ref = [r["name"] for r in control if r["refutes"]]
    nc_ok = len(not_completed_all) <= MAX_NOT_COMPLETED * planned_all
    if m_ref:
        main_v = "REFUTED"
    elif (len(both) >= MIN_INSTANCES and ties >= MIN_TIES and late >= MIN_LATE and nc_ok and not anomalies
          and not exposed):
        main_v = "CONFIRMED"
    else:
        main_v = "NOT REACHED"
    c_cnt = [r for r in control if r["bin"] == "counted" and not r["removed"]]
    control_v = "REFUTED" if c_ref else "PASSED"
    assert len(kept) == planned and len({r["name"] for r in runs}) == len(runs) == len(ALL_RUNS) * len(eligible)

    def tally(rs, key):
        out = {}
        for r in rs:
            out[r.get(key)] = out.get(r.get(key), 0) + 1
        return out

    res = dict(
        format="order-campaign-results/2",
        instances=dict(drawn=len(seeds), eligible=len(eligible), with_both_stories=len(both),
                       not_eligible={str(s): calib[s]["cause"] for s in seeds if calib[s] and calib[s]["eligible"] is False},
                       software_failure={str(s): calib[s]["cause"] for s in seeds if calib[s] and calib[s]["eligible"] is None},
                       not_calibrated={str(s): checks.get("not_calibrated", {}).get(str(s), "no calibration")
                                       for s in seeds if calib[s] is None},
                       removed_machines=checks.get("removed", {}), removed_seeds=sorted(removed)),
        main=dict(verdict=main_v, counted=len(cnt), ties=ties, late=late, refuting_runs=m_ref,
                  thresholds=dict(instances=MIN_INSTANCES, ties=MIN_TIES, late=MIN_LATE,
                                  max_not_completed=MAX_NOT_COMPLETED),
                  out_of_count=tally([r for r in owner if r["bin"] == "out of count"], "story"),
                  out_of_count_classes={r["name"]: [r["story"], r["cls"]] for r in owner if r["bin"] == "out of count"}),
        control=dict(verdict=control_v, counted=len(c_cnt), refuting_runs=c_ref, stories=tally(control, "story"),
                     out_of_count_classes={r["name"]: [r["story"], r["cls"]] for r in control if r["bin"] == "out of count"}),
        planned_runs=planned, not_completed={r["name"]: r["cause"] for r in not_completed},
        not_completed_fraction=round(len(not_completed_all) / planned_all, 4) if planned_all else None,
        not_completed_removed_machines={r["name"]: r["cause"] for r in not_completed_all if r["removed"]},
        procedure_anomalies=anomalies, removed_machines_anomalies=removed_anomalies,
        exposed_failures=exposed, interrupted_writes=interrupted, level2_only=oddities,
        verify_store_change_uV_max=max([r["verify_store_change_uV"] for r in runs
                                        if r.get("verify_store_change_uV") is not None], default=None),
        single_arrival_fires=[r["name"] for r in runs if r.get("single_arrival_fire")],
        r_writes_mismatches={r["name"]: r["r_writes"] for r in runs if r.get("r_writes")},
        r_arrival_gap_max_tu=max([r["r_arrival_gap_tu"] for r in runs if r.get("r_arrival_gap_tu") is not None],
                                 default=None),
        fallbacks=dict(by_instance={str(s): calib[s].get("fallbacks", []) for s in seeds if calib[s] and calib[s].get("fallbacks")},
                       total=sum(len((calib[s] or {}).get("fallbacks", [])) for s in seeds)),
        transition_zones=dict(by_instance={str(s): calib[s].get("zones", {}) for s in seeds if calib[s] and calib[s].get("zones")},
                              widths_uV=sorted(round(w * 1e6, 2) for s in seeds if calib[s]
                                               for w in calib[s].get("zones", {}).values())),
        per_instance={str(s): per_inst[s] for s in eligible},
        runs=runs,
    )
    (root / "RESULTS.json").write_text(json.dumps(res, indent=1))
    i = res["instances"]
    print(f"instances: {i['drawn']} drawn, {i['eligible']} eligible, {i['with_both_stories']} with both stories; "
          f"not eligible {len(i['not_eligible'])}, software failure {len(i['software_failure'])}, "
          f"not calibrated {len(i['not_calibrated'])}")
    print(f"main: {main_v}  counted {len(cnt)} (ties {ties}, late losers {late}), refuting runs {m_ref}")
    print(f"control: {control_v} ({len(c_cnt)} counted), refuting runs {c_ref}")
    print(f"not completed: {len(not_completed_all)} of {planned_all} (removed machines included); "
          f"procedure anomalies: {len(anomalies)}")
    print(f"R writes against the race history: {len(res['r_writes_mismatches'])} mismatches; largest arrival gap "
          f"{res['r_arrival_gap_max_tu']} tu")
    print(f"calibration fallbacks: {res['fallbacks']['total']}; transition zones (uV): {res['transition_zones']['widths_uV']}")
    return res


if __name__ == "__main__":
    main(sys.argv[1])
