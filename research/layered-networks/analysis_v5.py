"""Plan v5 campaign analysis: analysis.py's checks, with the v5 counting. Development only.

  analysis_v5.py MODE OUTDIR ROOT [ROOT ...] [the keys of analysis.py]

This is analysis.py's `main`, copied unchanged except for these listed changes:
1. **The driver** (LAUNCHER_DESIGN.md §3.2). In campaign and rehearsal modes, every root's ENV.json `campaign` must be
   exactly {driver_sha256 = sha(launch_v5.py), steps_provider_sha256 = sha(campaign.py), driver "launch_v5",
   template_sha256 = the frozen template, mode CAMPAIGN}. Any other driver, including campaign.py's own roots, any
   other template, test mode or a mix refuses.
2. **The v5 layer** (layer_v5), after analysis.py's layers and before the counts. Per home instance, from its SEALED
   prediction (seal/<name>.json, which launch_v5 seals from V5/):
   - not eligible under the frozen v5 eligibility (v5.eligibility.eligible false): K0 not counted, row "not_eligible_v5",
     with the reasons;
   - eligible, and an N0 arrival outside its sealed range (bound (b), report_v5, dates only): "premise violated, not
     counted" (row "premise_violated"), published with its observed and announced words;
   - otherwise analysis.py's K0 (held or refuted from the comparison) stands.
   - K3 is not counted in v5: the K3 counting under room_K3 is retired. The noise report (report_v5.noise_counts) and the
     three measures of PREDICTION_NOTE_2.md (the decided denominators; all sealed letters, F only and s only; lessons
     and tests) are published beside the verdict. The measures describe the rule; the verdict is counted on counted
     instances only (eligible before N, N0 finished, arrivals in the sealed ranges). The official verdict is K0.
3. **The thresholds** (decision of 2026-11-29): "established" at K0 needs at least 30 held instances and no
   refutation for NOT1, and at least 20 held instances and no refutation for ANDOR3 and for XOR3. They replace
   thresholds.json's K0 values, which are still read and checked as analysis.py does.
4. **The sizes**: DRAW_SIZES_V5 = NOT1 60, ANDOR3 32, XOR3 53 in campaign mode, and DRAW_SIZES_REHEARSAL_V5 = NOT1 6,
   ANDOR3 6, XOR3 20 in rehearsal mode (decisions of 2026-11-29). check_draw below is analysis.py's check_draw, called
   unchanged with these two size pins in place of analysis.py's DRAW_SIZES (60/32/37) and DRAW_SIZES_REHEARSAL (6/6/6).
5. **The rehearsal-2 plans** (decision of 2026-11-29). One draw and one announce of 6/6/32. In rehearsal mode the
   expected plans are plan_split3's 12 plans of the draw cut to its first 20 XOR3 (K01..K12), and, for the
   complementary wave, plan_split3's 12 plans of XOR3 indices 21..32 alone (W01..W12). The wave's plans are expected
   only when at least one root is a wave plan; a wave plan without its root is then a machine not executed.
6. **The rehearsals re-read by the campaign** (check_rehearsal_seeds below, in place of analysis.py's). Each rehearsal
   draw is checked by analysis.py's check_draw, unchanged, at its OWN sizes: rehearsal 1 at its historical 6/6/6
   (against its own freeze, analysis.REHEARSAL1), rehearsal 2 at 6/6/32. The exclusion follows the v5 register: the
   campaign's excluded= list must be byte for byte the exact union of the freeze's EXCLUDED.json (the register at the
   freeze) and both rehearsals' verified seeds with their noise seeds (analysis.campaign_list with the register in
   place of the second scan). second_scan= is not required; when it is given, it is a cross-check only: its seeds that
   the list lacks are reported, never added and never a refusal. Rehearsal 2's own list (rehearsal_excluded=) is
   checked as analysis.py checks it, the exact union of the register and rehearsal 1.
"""
import datetime  # noqa: F401  (used by the copied main)
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis import *  # noqa: E402,F401,F403  (analysis.py's checks, unchanged)
import analysis as A  # noqa: E402
import report_v5  # noqa: E402

FORMAT_V5 = "layered-campaign-analysis-v5/1"
THRESHOLDS_V5 = dict(NOT1=30, ANDOR3=20, XOR3=20)
DRAW_SIZES_V5 = dict(NOT1=60, ANDOR3=32, XOR3=53)
DRAW_SIZES_REHEARSAL_V5 = dict(NOT1=6, ANDOR3=6, XOR3=32)
REHEARSAL_MAIN_XOR3_V5 = 20
ROWS_V5 = A.ROWS + ("premise_violated", "not_eligible_v5")


def check_draw(kw, mode, outdir, tree_commit=None, **k):
    """Listed change 4: analysis.py's check_draw, unchanged, with the v5 size pins in place of its own for this call."""
    saved = A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL
    A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL = dict(DRAW_SIZES_V5), dict(DRAW_SIZES_REHEARSAL_V5)
    try:
        return A.check_draw(kw, mode, outdir, tree_commit, **k)
    finally:
        A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL = saved


def expected_plans_v5(draw, mode):
    """Listed change 5: (main plans, wave plans, template). Outside rehearsal mode: analysis.py's expected_plans, no
    wave."""
    if mode != "rehearsal":
        e, t = expected_plans(draw)
        return e, {}, t
    import plan_split3
    t = json.loads(CP.FROZEN_TEMPLATE.read_text())
    g = draw["groups"]
    x3 = list(g.get("XOR3") or [])
    main = dict(draw, groups={k: (v[:REHEARSAL_MAIN_XOR3_V5] if k == "XOR3" else v) for k, v in g.items()})
    plans, _ = plan_split3.split(main, t, MACHINES)
    wave = {}
    if x3[REHEARSAL_MAIN_XOR3_V5:]:
        wp, _ = plan_split3.split(dict(draw, groups=dict(XOR3=x3[REHEARSAL_MAIN_XOR3_V5:])), t, MACHINES)
        wave = {f"W{k:02d}": p for k, p in enumerate(wp, start=1)}
    return {f"K{k:02d}": p for k, p in enumerate(plans, start=1)}, wave, t


def _check_draw_at(sizes, rkw, mode, outdir, tree_commit, **k):
    """analysis.py's check_draw, unchanged, with its rehearsal size pin set to SIZES for this call only."""
    saved = A.DRAW_SIZES_REHEARSAL
    A.DRAW_SIZES_REHEARSAL = dict(sizes)
    try:
        return A.check_draw(rkw, mode, outdir, tree_commit, **k)
    finally:
        A.DRAW_SIZES_REHEARSAL = saved


def check_rehearsal_seeds(kw, draw_info, outdir, tree_commit, strict, mode=None, pre_announce=False):
    """Listed change 6 (docstring): analysis.py's check_rehearsal_seeds, with each rehearsal at its own sizes and the
    exclusion by the v5 register. The other refusals are analysis.py's, in the same order and words."""
    mode = mode if mode is not None else ("campaign" if strict else "test")
    pinned = json.loads((HERE / "EXCLUDED.json").read_text())
    required = dict(campaign=("rehearsal2", "rehearsal1"), rehearsal=("rehearsal1",)).get(mode, ())
    whose = "the campaign's" if mode != "rehearsal" else "rehearsal 2's"
    ex = set(json.loads(Path(kw["excluded"]).read_text())["seeds"])
    out, verified = {}, {}
    for name, pre, past, sz in (("rehearsal2", "rehearsal_", None, DRAW_SIZES_REHEARSAL_V5),
                                ("rehearsal1", "rehearsal1_", A.REHEARSAL1, A.DRAW_SIZES_REHEARSAL)):
        if mode == "rehearsal" and name == "rehearsal2":
            continue
        if f"{pre}draw" not in kw:
            if name in required:
                refuse(f"{mode} mode: {pre}draw= ({name}'s published DRAW.json) is required (its seeds must be excluded)")
            continue
        rkw = dict(draw=kw[f"{pre}draw"])
        if f"{pre}excluded" in kw:
            rkw["excluded"] = kw[f"{pre}excluded"]
        elif past is None:
            rkw["excluded"] = str(HERE / "EXCLUDED.json")
        else:
            refuse(f"{pre}excluded= is required: rehearsal 1's published list (sha256 {past['excluded_sha256'][:12]})")
        for k in ("announce", "activity"):
            if f"{pre}{k}" in kw:
                rkw[k] = kw[f"{pre}{k}"]
        rdraw, rinfo, _ = _check_draw_at(sz, rkw, "rehearsal", outdir, tree_commit, offline=not strict, past=past)
        verified[name] = (rdraw, Path(rkw["draw"]).read_bytes())
        seeds = draw_seeds_of(rdraw)
        missing = [x for x in seeds if x not in ex]
        missing_noise = [10 * x + j for x in seeds for j in range(4) if 10 * x + j not in ex]
        if missing or missing_noise:
            refuse(f"{whose} excluded= list lacks {name} seeds {missing} and noise seeds {missing_noise} "
                   f"(the list must add the earlier rehearsals' seeds)")
        if not parse_utc(rinfo["announce"]["push_utc"]) < parse_utc(draw_info["announce"]["push_utc"]):
            refuse(f"{name}'s announce ({rinfo['announce']['push_utc']}) is not earlier than {whose} announce "
                   f"({draw_info['announce']['push_utc']})")
        out[name] = dict(rinfo, seeds=len(seeds), all_excluded_with_noise_seeds=True, sizes_checked=dict(sz))
    of_r2 = "the freeze's EXCLUDED.json and rehearsal 1's verified seeds and noise seeds ([block rehearsal2-list])"
    if mode == "rehearsal":
        check_exact_list(kw["excluded"], rehearsal2_list(pinned, *verified["rehearsal1"]), f"{whose} excluded= list", of_r2)
        out["exact_union"] = dict(of="EXCLUDED.json + rehearsal 1", sha256=sha(kw["excluded"]))
    elif mode == "campaign":
        r2x = kw.get("rehearsal_excluded", str(HERE / "EXCLUDED.json"))
        check_exact_list(r2x, rehearsal2_list(pinned, *verified["rehearsal1"]),
                         "rehearsal 2's list (rehearsal_excluded=)", of_r2)
        check_exact_list(kw["excluded"], campaign_list(pinned, *verified["rehearsal2"], *verified["rehearsal1"]),
                         f"{whose} excluded= list",
                         "the register (the freeze's EXCLUDED.json) and both rehearsals' verified seeds and noise seeds")
        out["exact_union"] = dict(of="register + rehearsal 2 + rehearsal 1", sha256=sha(kw["excluded"]),
                                  register_sha256=sha(HERE / "EXCLUDED.json"),
                                  rehearsal2_list=dict(file=Path(r2x).name, sha256=sha(r2x)))
    if "second_scan" in kw:                                  # a cross-check only: reported, never added, never refused
        try:
            sc = json.loads(Path(kw["second_scan"]).read_text())
            extra = sorted(set(sc.get("seeds") or []) - ex)
            out["second_scan_cross_check"] = dict(file=Path(kw["second_scan"]).name, sha256=sha(kw["second_scan"]),
                                                  seeds_not_in_list=extra[:200], n_not_in_list=len(extra))
        except (OSError, ValueError) as e:
            out["second_scan_cross_check"] = dict(file=str(kw["second_scan"]), unreadable=repr(e))
    return out


def V5_DRIVER():
    return dict(driver_sha256=sha(HERE / "launch_v5.py"), steps_provider_sha256=sha(HERE / "campaign.py"),
                driver="launch_v5", template_sha256=CP.FROZEN_TEMPLATE_SHA256, mode="CAMPAIGN")


def root_driver_v5(root):
    env = json.loads((Path(root) / "ENV.json").read_text()) if (Path(root) / "ENV.json").exists() else {}
    c = env.get("campaign") or {}
    return {k: c.get(k) for k in ("driver_sha256", "steps_provider_sha256", "driver", "template_sha256", "mode")}


def layer_v5(res, M):
    """The v5 counting (item 2 of the docstring). Reads, through each Root, only verified files."""
    reports = []
    for r in res["instances"]:
        r["K3"] = dict(counted=False, retired_v5=True)
        tag = r["instance"].split("_")[0]
        if r.get("not_run") or r.get("unverified"):          # its planned reads stay in the coverage denominator
            reports.append(report_v5.failed_instance_report(r["instance"], tag, r["seed"]))
            continue
        R, name = M[r["machine"]]["R"], r["instance"]
        rel = f"{name}/seal/{name}.json"
        if not R.exists(rel):
            r["K0"] = dict(counted=False, not_sealed=True)
            reports.append(report_v5.failed_instance_report(name, tag, r["seed"]))
            continue
        pred = R.json(rel)
        v5 = pred.get("v5")
        if v5 is None:
            refuse(f"{R.path}: {rel} has no v5 fields (sealed by stage_d6, not by the v5 chain)")
        status = R.json(f"{name}/status.json")
        for n in range(4):
            if R.exists(f"{name}/N{n}/noisy_record.json"):
                R.file(f"{name}/N{n}/noisy_record.json")          # under a verified manifest, or refused
        rep = report_v5.instance_report(name, pred, R.path / name, status)
        reports.append(rep)
        n0 = rep["rounds"]["N0"]
        r["v5"] = dict(eligible=rep["eligible"], designated_noisy=rep["designated_noisy"],
                       why=(v5.get("eligibility") or {}).get("why"), N0_arrivals_in_range=n0.get("arrivals_in_range"),
                       N0_outside=n0.get("outside"), rounds={k: {x: v.get(x) for x in ("designated", "finished",
                                                                                      "compared", "cause",
                                                                                      "arrivals_in_range")}
                                                             for k, v in rep["rounds"].items()})
        if not rep["eligible"]:
            r["K0"] = dict(counted=False, not_eligible_v5=True)
        elif n0.get("arrivals_in_range") is False:
            r["K0"] = dict(counted=False, premise_violated=True)
            r["v5"]["published"] = dict(observed=n0.get("announced"), outside=n0.get("outside"))
            if n0.get("symbol_mismatches"):                  # flagged at the TOP of the results (preregistration §5)
                res.setdefault("machines_attention", []).append(
                    f"PREMISE VIOLATED WITH A DIFFERING WORD: {name} on {r['machine']}: an N0 arrival outside its sealed "
                    f"range and {len(n0['symbol_mismatches'])} letter(s) differing from the seal. Not a refutation, "
                    f"not counted; published in full under counts.premise_violated")
    res["noise_v5"] = report_v5.noise_counts(reports)
    res["measures_v5"] = report_v5.measures(reports)
    regroup(res, lambda g, level: THRESHOLDS_V5[tag_v5(g)] if level == "K0" else 10 ** 9)
    for g, v in res["groups"].items():
        v["K3"]["verdict"] = "not counted in v5 (the noise report is exploratory; the official verdict is K0)"
    res["family"] = family_of(res["groups"])
    res["family"]["K3"] = "not counted in v5"
    res["thresholds_v5"] = THRESHOLDS_V5
    return rt(res)


def tag_v5(g):
    return g if g in THRESHOLDS_V5 else g.split("_")[0]


def layer_counts_v5(res, sizes):
    """analysis.layer_counts, with the two v5 rows (and its check of every group against the expected size)."""
    failed = {}
    for f in res.get("run_failed", []):
        levels = ("K0", "K3") if f["level"] == "stage D" else (f["level"],)
        for lv in levels:
            failed.setdefault((f.get("machine"), f["instance"], lv), f.get("first_failing"))
    out = {}
    for g in sorted(res["groups"]):
        rs = sorted((r for r in res["instances"] if r["group"] == g), key=lambda r: (r["machine"], r["instance"]))
        out[g] = {}
        for lv in ("K0", "K3"):
            row = {k: [] for k in ROWS_V5}
            for r in rs:
                x = r.get(lv) or {}
                name = r["instance"]
                if r.get("not_run"):
                    row["not_run"].append(dict(instance=name, machine=r["machine"], why=r.get("why")))
                elif x.get("counted") and x.get("refuted") and x.get("stopped_by_own_check"):
                    row["refuted_stopped_by_own_check"].append(dict(instance=name))
                elif x.get("counted") and x.get("refuted"):
                    row["refuted"].append(name)
                elif x.get("counted"):
                    row["held"].append(name)
                elif x.get("premise_violated"):
                    row["premise_violated"].append(dict(instance=name, outside=(r.get("v5") or {}).get("N0_outside")))
                elif x.get("not_eligible_v5"):
                    row["not_eligible_v5"].append(dict(instance=name, why=(r.get("v5") or {}).get("why")))
                elif x.get("premise_flagged_D4"):
                    row["premise_flagged_D4"].append(name)
                elif x.get("not_sealed"):
                    row["not_sealed"].append(dict(instance=name))
                elif (r["machine"], name, lv) in failed:
                    ff = failed[(r["machine"], name, lv)] or never_run(r, lv)
                    row["not_completed"].append(dict(instance=name, step=ff.get("step"), status=ff.get("status")))
                else:
                    row["no_prediction"].append(name)
            n = {k: len(v) for k, v in row.items()}
            if sum(n.values()) != len(rs):
                refuse(f"the counts of {g} {lv} do not sum to its instances: {n} vs {len(rs)}")
            if sizes is not None and len(rs) != sizes[g]:
                refuse(f"{g} has {len(rs)} instances in the analysis, not the drawn size {sizes[g]}")
            out[g][lv] = dict(instances=len(rs), counted=n["held"] + n["refuted"] + n["refuted_stopped_by_own_check"],
                              **{k: dict(n=n[k], list=row[k]) for k in ROWS_V5})
    res["counts"] = out
    for g, v in res["counts"].items():
        if v["K0"]["counted"] != res["groups"][g]["K0"]["counted"]:
            refuse(f"the counts of {g} K0 differ from the verdict's: {v['K0']['counted']} vs {res['groups'][g]['K0']['counted']}")
    return rt(res)


def main(mode, outdir, *args):
    if sys.flags.optimize:                                 # A5
        refuse("Python runs with -O (sys.flags.optimize): run analysis.py without it")
    if mode not in MODES:
        refuse(f"mode {mode!r} is none of {', '.join(MODES)}")
    strict = mode != "test"                                # campaign and rehearsal: every campaign-mode refusal
    args = [str(a) for a in args]
    kw = {}
    for a in args:                                          # A4
        if "=" in a:
            k, v = a.split("=", 1)
            if k not in KEYS:
                refuse(f"unknown argument {a!r} (keys: {', '.join(KEYS)}; a root path cannot contain '=')")
            if k in kw:
                refuse(f"argument {k} given twice")
            kw[k] = v
    roots = [Path(a).resolve() for a in args if "=" not in a]
    if not roots:
        refuse("no root")
    if len(set(roots)) != len(roots):                       # D9
        refuse(f"a root is given more than once: {sorted(str(r) for r in roots if roots.count(r) > 1)}")
    for r in roots:
        if not r.is_dir():
            refuse(f"{r} is not a folder")
    out = Path(outdir).resolve()
    for r in roots:
        if out == r or r in out.parents:
            refuse(f"OUTDIR {out} lies inside the root {r}")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):     # B10
        refuse(f"OUTDIR {out} exists and is not an empty folder")
    drivers = {f"root_{k}": root_driver_v5(r) for k, r in enumerate(roots, start=1)}
    times = kw.get("times", "github")
    tf = Path(kw.get("thresholds", str(HERE / "thresholds.json"))).resolve()
    controls = kw.get("controls")
    pc = CP.pins_check()
    if strict:
        if CP.pins_refusal(pc):
            refuse(f"{mode} mode: " + CP.pins_refusal(pc))
        pinned = {p: h for fs in json.loads(CP.PINS.read_text())["groups"].values() for p, h in fs.items()}
        if tf != (HERE / "thresholds.json").resolve() or pinned.get("research/layered-networks/thresholds.json") != sha(tf):
            refuse(f"{mode} mode reads the pinned thresholds.json only")
        if times != "github":                                          # B7
            refuse(f"{mode} mode: times must be github, not {times!r}")
        noise_commit = json.loads(CP.FROZEN_TEMPLATE.read_text())["noise_commit"]
        trees = [p for p, h in CP.worktrees() if h == noise_commit and CP.git_head(p)[1]]
        if not trees:
            refuse(f"{mode} mode: no clean worktree at the template's noise_commit {noise_commit[:12]}")
        want = (Path(trees[0]) / "research" / "layered-networks").resolve()
        if controls is not None and Path(controls).resolve() != want:
            refuse(f"{mode} mode: controls must be the noise tree at {noise_commit[:12]} ({want})")
        controls = str(want)
        bad = [m for m, d in drivers.items() if d != V5_DRIVER()]             # §3.2: exactly the launch_v5 pair
        if bad:
            refuse(f"roots not run by this launch_v5.py (steps of this campaign.py) on the frozen template in campaign "
                   f"mode: {bad}")
        bad = [f"root_{k}" for k, r in enumerate(roots, start=1) if root_pins(r) != pc["pins_sha256"]]
        if bad:
            refuse(f"roots whose driver checked another FREEZE_PINS.json than this tree's ({pc['pins_sha256'][:12]}): {bad}")
        if "draw" not in kw:
            refuse(f"{mode} mode: draw=DRAW.json is required")
        # listed change 6: second_scan= is not required in v5 (the register is the reference; the scan a cross-check)
    if mode != "campaign" and "second_scan" in kw:
        refuse(f"{mode} mode: second_scan= is for campaign mode only")
    th = json.loads(tf.read_text())
    tips = None
    if "tips" in kw:
        tips = dict(file=Path(kw["tips"]).name, sha256=sha(kw["tips"]), tips=json.loads(Path(kw["tips"]).read_text()))
    # D10: every manifest line of every root, before anything is read
    Rs = [Root(r) for r in roots]
    bad = {str(R.path): R.walk() for R in Rs}
    bad = {k: v for k, v in bad.items() if v}
    if bad:
        refuse("files that differ from their manifests, or are missing: " + json.dumps(bad)[:4000])
    # D8, D9: the machines
    out.mkdir(parents=True, exist_ok=True)
    draw_info, notice, template_rule, sizes = None, [], None, None
    M = {}
    if "draw" in kw:
        draw, draw_info, dn = check_draw(kw, mode, out, pc.get("tree_commit"))
        sizes = draw_info["sizes"]
        if dn:
            notice.append(dn)
        if mode in ("campaign", "rehearsal") or (("rehearsal_draw" in kw or "rehearsal1_draw" in kw)
                                                  and draw_info.get("recomputed")):
            draw_info["rehearsal"] = check_rehearsal_seeds(kw, draw_info, out, pc.get("tree_commit"), strict, mode)
        expected, wave, tmpl = expected_plans_v5(draw, mode)
        template_rule = tmpl["testError_rule"]
        by = {}
        for R in Rs:
            k = match_plan(R, dict(expected, **wave), strict)
            if k in by:
                refuse(f"two roots on machine {k}: {by[k].path} and {R.path}")
            by[k] = R
        if any(k in wave for k in by):
            expected = dict(expected, **wave)
            notice.append("the complementary wave's plans W01..W12 are expected: at least one root is a wave plan")
        elif mode == "rehearsal" and sizes is not None and "XOR3" in sizes:
            sizes = dict(sizes, XOR3=min(sizes["XOR3"], REHEARSAL_MAIN_XOR3_V5))   # no wave: the first 20 XOR3
        for k, p in expected.items():
            M[k] = dict(R=by.get(k), plan=rt(p))
    else:
        for k, R in enumerate(Rs, start=1):
            plan = R.json("PLAN.json") or R.json("PLAN_INPUT.json")
            if plan is None:
                refuse(f"{R.path}: no PLAN.json")
            M[f"machine_{k}"] = dict(R=R, plan=plan)
        notice.append("no draw: the expected plans are each root's own PLAN.json (test mode, no draw=)")
    if strict and template_rule is None:
        refuse(f"{mode} mode: no expected plans")
    seen = {}
    for k, m in M.items():
        if m["R"] is None:
            continue
        check_folders(m["R"], m["plan"])
        for name, g, s in home_instances(m["plan"]):
            if (m["R"].path / name / "status.json").exists():
                if (g, s) in seen:
                    refuse(f"the home instance {g} {s} is in more than one root: {seen[(g, s)]} and {k}")
                seen[(g, s)] = k
    logs = {}
    if strict:                    # N3: no drawn instance was sealed before its draw's round (a seed reused or not excluded)
        import beacon_chain
        import beacon_verify
        t_round = datetime.datetime.fromtimestamp(beacon_verify.round_time(beacon_chain.QUICKNET, draw_info["round"]),
                                                  datetime.timezone.utc)
        drawn = {n for m in M.values() for n, g, s in home_instances(m["plan"])}
        early = []
        for k, m in M.items():
            sp_ = m["plan"].get("seal_push") or {}
            if not sp_ or sp_.get("dry"):
                continue
            lines, tm, err = log_for(sp_, logs, times, strict, out)
            early += [f"{x['instance']} on {sp_['branch']} ({tm[x['commit']]})" for x in lines
                      if x["instance"] in drawn and x["commit"] in tm and parse_utc(tm[x["commit"]]) < t_round]
        if early:
            refuse(f"drawn instances sealed before the draw's round ({t_round.isoformat()}): {early}")
    if mode == "rehearsal":
        notice.insert(0, "REHEARSAL: not the campaign; its outcomes count for no claim")
    before = sums_of(roots)
    build = kernel_library(out)
    res = layer_seals(M, times, build, th, strict, template_rule, out, logs)
    res = layer_stage_n_seal_log(res, M, th)
    res = layer_thresholds(res, tf, th)
    res = layer_record_seal_log(res, M)
    res = layer_duplicates(res, M, controls)
    res = layer_d4(res, M)
    res = layer_v5(res, M)
    res = layer_counts_v5(res, sizes)
    after = sums_of(roots)
    if after != before:
        refuse(f"a root's SHA256SUMS changed during the analysis: {before} -> {after}")
    notice += res.pop("machines_attention", [])
    detail = {}
    for k, m in M.items():
        R = m["R"]
        if R is None:
            detail[k] = dict(root=None)
            continue
        rr = R.json("RESULT.json") if R.finished else R.json("RESULT_INSTANCES.json") if R.instances_done else None
        detail[k] = dict(root=str(R.path), finished=R.finished, instances_done=R.instances_done,
                         job_errors=(rr or {}).get("job_errors"), stopped_for_disk=(rr or {}).get("stopped_for_disk"),
                         files_verified=len(R.verified), files_anchored_by_status=sorted(R.anchored),
                         files_read=len(R.reads), files_read_unmanifested=sorted(x for x in R.reads
                                                                                 if x not in R.verified and x not in R.anchored))
    pre = "REHEARSAL: " if mode == "rehearsal" else ""
    for g, v in res["groups"].items():                    # A8 and the rehearsal, in the verdict lines
        note = ((res.get("d4_audit") or {}).get("groups") or {}).get(g, {}).get("note")
        for lv in ("K0", "K3"):
            v[lv]["verdict"] = pre + v[lv]["verdict"] + (f" ({note})" if note and lv == "K0" else "")
    res["family"] = {lv: pre + x for lv, x in res["family"].items()}
    res.update(format=FORMAT_V5, analysis_sha256=sha(HERE / "analysis.py"), analysis_v5_sha256=sha(__file__),
               mode=mode.upper(),
               NOTICE=notice, draw=draw_info, machines_detail=detail, tips=tips,
               unmanifested_rule=UNMANIFESTED, own_check_rule=dict(prefix="failed: ", simulator_end=list(SIMULATOR_END)),
               stage_d_script_rule=RULE10, kernel_sources_sha256=CP.KERNEL_SOURCES, root_drivers=drivers,
               roots_sha256sums=dict(before=before, after=after), pins=pc)
    (out / "RESULTS.json").write_bytes(canon(res))
    listed = [out / "RESULTS.json"] + (sorted((out / "activity").glob("*.json")) if (out / "activity").exists() else [])
    (out / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(out)}\n" for p in listed))
    print(json.dumps(dict(results_sha256=sha(out / "RESULTS.json"), mode=res["mode"], notice=notice,
                          counts={g: {lv: {k: (x[k]["n"] if isinstance(x[k], dict) else x[k]) for k in ("counted",) + ROWS_V5}
                                      for lv, x in v.items()} for g, v in res["counts"].items()}), indent=1))
    return True




if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
