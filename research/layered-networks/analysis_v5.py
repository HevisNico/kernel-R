"""Plan v5 campaign analysis: analysis.py's checks, with the v5 counting. Pinned by the v5 freeze (FREEZE_PINS.json).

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
   - K3, an official level counted apart from K0 (decision of 2026-11-29, layer_k3_v5): analysis.py's K3 counting
     under room_K3, read from the seal, with the v5 layer and R1 applied per noisy round (each of N1-N3 judged on its
     own, dates first, against the same sealed ranges as N0: a round out of range has its letters not judged; refuted
     as soon as a round in range refutes, even when another is out of range; otherwise premise violated, not counted,
     flagged at the top, when a round is out of range; otherwise held when the three rounds are complete and agree,
     not completed when one is missing). A K3 candidate needs room_K3 and the frozen v5 eligibility; an instance
     without room is observed, with no claim. The threshold is thresholds.json's K3 (5), checked equal to
     v5_rules.THRESHOLDS_K3. v5_rules.verdict_table_k3 must agree with the K3 rows, or the analysis refuses.
   - The noise report (report_v5.noise_counts) and the three measures of PREDICTION_NOTE_2.md (the decided
     denominators; all sealed letters, F only and s only; lessons and tests) are published beside the verdict. The
     measures describe the rule; the verdict is counted on counted instances only.
   - In rehearsal mode, R2 (v5_rules.rehearsal2_k3) is read from the seals of the XOR3 instances and published.
3. **The thresholds** (decision of 2026-11-29): "established" at K0 needs at least 30 held instances and no
   refutation for NOT1, and at least 20 held instances and no refutation for ANDOR3 and for XOR3. They replace
   thresholds.json's K0 values, which are still read and checked as analysis.py does.
4. **The sizes**: DRAW_SIZES_V5 = NOT1 60, ANDOR3 32, XOR3 53 in campaign mode, and DRAW_SIZES_REHEARSAL_V5 = NOT1 6,
   ANDOR3 6, XOR3 32 in rehearsal mode (decisions of 2026-11-29; the plans use 20, plus the optional wave of 12). check_draw below is analysis.py's check_draw, called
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
7. **The seal check** (regenerate_v5, and layer_seals copied with it). The seal is V5/prediction.json. The analysis
   regenerates it: stage_d6 predict in a fresh folder (equal to D/prediction.json), then stage_d7 augment on it
   (equal to the seal, byte for byte), and checks that the seal minus its v5 field and the entries stage_d7 adds to
   `code` is D/prediction.json, and that V5/prediction.json is the seal. layer_seals is copied with that call, with
   r["seal"].regeneration_state ("identical", "different", "failed") added for layer_v5, and with the ls-remote source
   described as "an ls-remote log"; nothing else differs from analysis.py's.
8. **The v5 campaign announce** (format layered-draw-announce/3, campaign mode only, on this path only; analysis.py's
   /1 and /2 stay unchanged for the historical records). Its lines: format, mode campaign, excluded_sha256 (the
   campaign's exclusion list), register_sha256 (the register, the freeze's EXCLUDED.json), sizes, and optionally
   second_scan_sha256. At the announce's exact commit the verifier re-reads EXCLUDED_PUBLISHED.json and
   EXCLUDED_REGISTER.json and checks both sha256 values; the register must be the freeze's EXCLUDED.json byte for byte;
   it then REBUILDS the list from the register and both rehearsals' verified seeds (campaign_list) and requires byte
   equality, so a list with any seed added or missing is refused even with its sha256 recomputed. A cited second
   scan must be at the commit with that sha256 (a cross-check only, never a seed source); the old scan-verify record
   is not read.
"""
import datetime  # noqa: F401  (used by the copied main)
import hashlib
import json
import tempfile
import subprocess
import shutil
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analysis import *  # noqa: E402,F401,F403  (analysis.py's checks, unchanged)
import analysis as A  # noqa: E402
import report_v5  # noqa: E402
import v5_rules as V5R  # noqa: E402

FORMAT_V5 = "layered-campaign-analysis-v5/1"
THRESHOLDS_V5 = dict(NOT1=30, ANDOR3=20, XOR3=20)
DRAW_SIZES_V5 = dict(NOT1=60, ANDOR3=32, XOR3=53)
DRAW_SIZES_REHEARSAL_V5 = dict(NOT1=6, ANDOR3=6, XOR3=32)
REHEARSAL_MAIN_XOR3_V5 = 20
ROWS_V5 = A.ROWS + ("premise_violated", "not_eligible_v5")


def check_draw(kw, mode, outdir, tree_commit=None, **k):
    """Listed change 4: analysis.py's check_draw, unchanged, with the v5 size pins in place of its own for this call."""
    saved = (A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL, A.parse_announce, A.check_announce_files, A.check_scan_verify,
             A.ANNOUNCE_PUBLISHED)
    A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL = dict(DRAW_SIZES_V5), dict(DRAW_SIZES_REHEARSAL_V5)
    if mode == "campaign":                                # listed change 8: the /3 announce, on this path only
        A.parse_announce, A.check_announce_files = parse_announce_v5, check_announce_files_v5
        A.check_scan_verify = lambda *a_, **k_: None      # the scan-verify record of the withdrawn procedure is not read
        A.ANNOUNCE_PUBLISHED = (A.ANNOUNCE_LIST_FILE, A.ANNOUNCE_SCAN_FILE, ANNOUNCE_REGISTER_FILE)   # read at the commit
    try:
        return A.check_draw(kw, mode, outdir, tree_commit, **k)
    finally:
        (A.DRAW_SIZES, A.DRAW_SIZES_REHEARSAL, A.parse_announce, A.check_announce_files, A.check_scan_verify,
         A.ANNOUNCE_PUBLISHED) = saved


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


ANNOUNCE_FORMAT_V5 = "layered-draw-announce/3"
ANNOUNCE_REGISTER_KEY = "register_sha256"
ANNOUNCE_REGISTER_FILE = "EXCLUDED_REGISTER.json"
ANNOUNCE_V5_KEYS = ("format", "mode", "excluded_sha256", ANNOUNCE_REGISTER_KEY, "sizes")
_ANNOUNCE_V5 = {}                                        # the v5 campaign announce's commit files, once read


def parse_announce_v5(b):
    """Listed change 8: the v5 campaign announce (/3). It serves campaign mode only (the rehearsals keep analysis.py's
    parser); any other format, /1 and /2 included, is refused."""
    try:
        lines = b.decode().split("\n")
    except UnicodeDecodeError:
        refuse("DRAW_ANNOUNCE.txt is not UTF-8")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    kv = dict((ln.split(" ", 1) + [""])[:2] for ln in lines)
    fmt = kv.get("format")
    if fmt != ANNOUNCE_FORMAT_V5:                         # this parser serves the campaign only
        refuse(f"DRAW_ANNOUNCE.txt: format {fmt!r}: campaign mode reads {ANNOUNCE_FORMAT_V5} only on the v5 path")
    extra = set(kv) - set(ANNOUNCE_V5_KEYS)
    if len(kv) != len(lines) or not set(ANNOUNCE_V5_KEYS) <= set(kv) or extra - {A.ANNOUNCE_SCAN_KEY}:
        refuse(f"DRAW_ANNOUNCE.txt in {ANNOUNCE_FORMAT_V5} is not exactly the lines {ANNOUNCE_V5_KEYS}, plus optionally "
               f"{A.ANNOUNCE_SCAN_KEY}")
    if kv["mode"] != "campaign":
        refuse(f"DRAW_ANNOUNCE.txt: {ANNOUNCE_FORMAT_V5} is the campaign announce only, not mode {kv['mode']!r}")
    for k in ("excluded_sha256", ANNOUNCE_REGISTER_KEY, A.ANNOUNCE_SCAN_KEY):
        v = kv.get(k)
        if v is not None and not (len(v) == 64 and all(c in "0123456789abcdef" for c in v)):
            refuse(f"DRAW_ANNOUNCE.txt: {k} {v[:80]!r} is not exactly 64 lowercase hex characters")
    try:
        sizes = {g: int(v) for g, v in (x.split("=") for x in kv["sizes"].split())}
    except ValueError:
        refuse(f"DRAW_ANNOUNCE.txt: sizes {kv['sizes']!r}")
    out = dict(format=fmt, mode="campaign", excluded_sha256=kv["excluded_sha256"],
               register_sha256=kv[ANNOUNCE_REGISTER_KEY], sizes=sizes)
    out[A.ANNOUNCE_SCAN_KEY] = kv.get(A.ANNOUNCE_SCAN_KEY)   # None when not cited (analysis.py indexes the key)
    return out


def check_announce_files_v5(at, An, kw, mode):
    """Listed change 8, O1 for /3: the files at the exact announce commit. The list and the register must be there
    with the announced sha256; the register must be the freeze's EXCLUDED.json; a cited second scan must be there
    with its sha256; each byte-equal to its key's file when given. The rebuild of the list is check_campaign_announce_v5."""
    if An.get("format") != ANNOUNCE_FORMAT_V5:
        return A.check_announce_files(at, An, kw, mode)
    pairs = [(A.ANNOUNCE_LIST_FILE, "excluded_sha256", "excluded"), (ANNOUNCE_REGISTER_FILE, ANNOUNCE_REGISTER_KEY, None)]
    if An.get(A.ANNOUNCE_SCAN_KEY) is not None:
        pairs.append((A.ANNOUNCE_SCAN_FILE, A.ANNOUNCE_SCAN_KEY, "second_scan"))
    for name, key, arg in pairs:
        b = at.get(name)
        if b is None:
            refuse(f"the announce commit has no {name}: the announced {key} names nothing published")
        if hashlib.sha256(b).hexdigest() != An.get(key):
            refuse(f"the announce commit's {name} has sha256 {hashlib.sha256(b).hexdigest()[:12]}, not the announced "
                   f"{key} {str(An.get(key))[:12]}")
        if arg and arg in kw and read_file(kw[arg], f"{arg}=") != b:
            refuse(f"the {arg}= file is not byte-equal to the announce commit's {name}")
    if at[ANNOUNCE_REGISTER_FILE] != (HERE / "EXCLUDED.json").read_bytes():
        refuse(f"the announce commit's {ANNOUNCE_REGISTER_FILE} is not the freeze's EXCLUDED.json (the register)")
    _ANNOUNCE_V5.update(at=dict(at), announce=dict(An))


def check_campaign_announce_v5(at, An, r2, rb2, r1, rb1):
    """Listed change 8: the link between the two announced files. Both sha256 values again, then the list REBUILT from
    the register and both rehearsals' verified seeds and noise seeds (campaign_list), byte for byte."""
    lb, rg = at.get(A.ANNOUNCE_LIST_FILE), at.get(ANNOUNCE_REGISTER_FILE)
    if lb is None or rg is None:
        refuse("the v5 campaign announce commit lacks its list or its register")
    if hashlib.sha256(lb).hexdigest() != An["excluded_sha256"] or hashlib.sha256(rg).hexdigest() != An[ANNOUNCE_REGISTER_KEY]:
        refuse("the v5 campaign announce's files do not have the announced sha256 values")
    want = campaign_list(json.loads(rg), r2, rb2, r1, rb1)
    if lb != want:
        g, w = set(json.loads(lb).get("seeds") or []), set(json.loads(want)["seeds"])
        refuse(f"the announced exclusion list is not the register plus both rehearsals' seeds and noise seeds: "
               f"{len(g - w)} added {sorted(g - w)[:10]}, {len(w - g)} missing {sorted(w - g)[:10]}")
    return dict(rebuilt_equal=True, list_sha256=An["excluded_sha256"], register_sha256=An[ANNOUNCE_REGISTER_KEY])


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
        if _ANNOUNCE_V5.get("at") is not None:              # online: the announce commit's own files, rebuilt
            out["announce_v5"] = check_campaign_announce_v5(_ANNOUNCE_V5["at"], _ANNOUNCE_V5["announce"],
                                                            *verified["rehearsal2"], *verified["rehearsal1"])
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
        tag = r["instance"].split("_")[0]
        if r.get("not_run") or r.get("unverified"):          # its planned reads stay in the coverage denominator
            reports.append(report_v5.failed_instance_report(r["instance"], tag, r["seed"]))
            continue
        R, name = M[r["machine"]]["R"], r["instance"]
        rel = f"{name}/seal/{name}.json"
        if not R.exists(rel):
            r["K0"] = dict(counted=False, not_sealed=True)
            r["K3"] = dict(counted=False, not_sealed=True)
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
        # A seal defect (decision of 2026-11-29). The regeneration state is EXPLICIT (regeneration_state, written by
        # layer_seals from regenerate_v5): "identical", "different" or "failed"; never inferred from the absence of a
        # regenerated prediction.
        # - identical (the defect is in the seal log alone): the seal's v5 status holds, for every row, agreements
        #   included: ineligible -> not_eligible_v5; an arrival out of range -> premise_violated; eligible and in range
        #   -> the K0 analysis.py gave (a refutation stays, with seal_defect; an agreement counts for nothing). The
        #   recomputation establishes what the rule would have announced; the log only when the seal was published.
        # - different or failed: the v5 status is NOT ESTABLISHED. K0 is analysis.py's (an observed refutation stays,
        #   counted; an agreement counts for nothing); nothing is reclassified, and none is created. The sealed (and
        #   the regenerated) v5 fields are published for information only, and the instance enters the measures and
        #   the noise report as "no prediction produced because of a failure".
        # - every defect is at the top of the results with its exact cause.
        seal = r.get("seal") or {}
        k0_ = r.get("K0") or {}
        defect = (seal.get("regenerated_identical") is False or bool(k0_.get("seal_defect")) or bool(k0_.get("not_sealed"))
                  or seal.get("log_ok") is False)
        state = None
        if defect:
            state = "identical" if seal.get("regenerated_identical") is True else seal.get("regeneration_state")
            if state not in ("identical", "different", "failed"):
                refuse(f"{name}: a seal defect with no explicit regeneration state ({seal.get('regeneration_state')!r})")
        n0 = rep["rounds"]["N0"]
        sealed_info = dict(eligible=rep["eligible"], N0_arrivals_in_range=n0.get("arrivals_in_range"),
                           designated_noisy=rep["designated_noisy"])
        if state in ("different", "failed"):
            regen = _REGEN_V5.get((str(R.path), name)) if state == "different" else None
            info = None
            if regen is not None:
                rr = report_v5.instance_report(name, regen, R.path / name, status)
                info = dict(eligible=rr["eligible"], N0_arrivals_in_range=rr["rounds"]["N0"].get("arrivals_in_range"),
                            designated_noisy=rr["designated_noisy"])
            reports.append(report_v5.failed_instance_report(name, tag, r["seed"]))
            r["v5"] = dict(status="not established", eligible=None, designated_noisy=None, N0_arrivals_in_range=None,
                           N0_outside=None, rounds={},
                           eligibility_from=f"none: the v5 seal {'regenerates differently' if state == 'different' else 'could not be regenerated'}",
                           sealed_for_information=sealed_info, regenerated_for_information=info)
            k0 = r.get("K0") or {}
            outcome = ("the refutation stands, counted" if k0.get("counted") and k0.get("refuted") else
                       "an agreement under a defective seal counts for nothing" if k0.get("not_sealed") else "not counted")
            res.setdefault("machines_attention", []).append(
                f"{'REFUTED WITH A SEAL DEFECT' if k0.get('counted') and k0.get('refuted') else 'SEAL DEFECT'}: {name} on "
                f"{r['machine']}: the v5 seal "
                + ("regenerates differently" if state == "different" else "could not be regenerated")
                + f" ({seal.get('regeneration_why')}); its v5 status is not established and no v5 field reclassifies it; "
                + outcome)
            continue
        reports.append(rep)
        v5status = "ineligible" if not rep["eligible"] else "premise_violated" if n0.get("arrivals_in_range") is False \
            else "eligible"
        r["v5"] = dict(status=v5status, eligible=rep["eligible"], designated_noisy=rep["designated_noisy"],
                       eligibility_from="the seal" if state is None else
                       "the seal, regenerated identical (the defect is in the seal log)",
                       why=(v5.get("eligibility") or {}).get("why"), N0_arrivals_in_range=n0.get("arrivals_in_range"),
                       N0_outside=n0.get("outside"), rounds={k: {x: v.get(x) for x in ("designated", "finished",
                                                                                      "compared", "cause",
                                                                                      "arrivals_in_range")}
                                                             for k, v in rep["rounds"].items()})
        if n0.get("partial"):                              # a partial N0 record: what was verified, what is missing
            r["v5"]["N0_partial"] = dict(reads_line=n0.get("reads_line"), reads_judged=n0.get("reads_judged"),
                                         reads_planned=n0.get("reads_planned"), arrivals_observed=n0.get("arrivals_observed"),
                                         reads_without_arrivals=n0.get("reads_without_arrivals"), N0_step=n0.get("cause"))
        layer_k3_v5(res, r, rep, v5status, v5)
        if v5status == "ineligible":
            r["K0"] = dict(counted=False, not_eligible_v5=True)
        elif v5status == "premise_violated":
            stopped0 = bool(((r.get("comparisons") or {}).get("C0") or {}).get("stopped_by_own_check"))
            r["K0"] = dict(counted=False, premise_violated=True, **({"stopped_by_own_check": True} if stopped0 else {}))
            r["v5"]["published"] = dict(observed=n0.get("announced"), outside=n0.get("outside"),
                                        stopped_by_own_check=stopped0)
            if n0.get("symbol_mismatches") or stopped0:     # flagged at the TOP of the results (preregistration §5)
                what = (f"{len(n0['symbol_mismatches'])} letter(s) differing from the seal" if n0.get("symbol_mismatches")
                        else "its N0 stopped by its own check")
                res.setdefault("machines_attention", []).append(
                    f"PREMISE VIOLATED WITH {'A DIFFERING WORD' if n0.get('symbol_mismatches') else 'A STOP BY ITS OWN CHECK'}: "
                    f"{name} on {r['machine']}: an N0 arrival outside its sealed range ({len(n0.get('outside') or [])} "
                    f"out of range) and {what}. Dates first: premise violated, so it does NOT enter the group's "
                    f"refutation count; not counted; published first, in full under counts.premise_violated")
        if state == "identical":                          # the seal-log defect, at the top, whatever the outcome
            k0 = r.get("K0") or {}
            outcome = ("the refutation stands, counted" if k0.get("counted") and k0.get("refuted") else
                       "not eligible in v5, not counted" if k0.get("not_eligible_v5") else
                       "premise violated, not counted" if k0.get("premise_violated") else
                       "an agreement under a defective seal counts for nothing" if k0.get("not_sealed") else
                       "not counted")
            res.setdefault("machines_attention", []).append(
                f"SEAL-LOG DEFECT: {name} on {r['machine']}: the v5 seal regenerated identical; the defect is in the "
                f"seal log ({(seal.get('log') or {}).get('why') or 'see seal_defects'}); {outcome}")
    for r in res["instances"]:
        if r.get("v5") is not None:
            k0 = r.get("K0") or {}
            r["v5"]["N0_stopped_by_own_check"] = bool(((r.get("comparisons") or {}).get("C0") or {}).get(
                "stopped_by_own_check"))
            r["v5"]["enters_refutation_count"] = bool(k0.get("counted") and k0.get("refuted"))
            k3 = r.get("K3") or {}
            r["v5"]["enters_refutation_count_K3"] = bool(k3.get("counted") and k3.get("refuted"))
    v5_invariant_reports(res, reports)
    res["verdict_v5"] = verdict_v5(res)
    res["verdict_v5_K3"] = verdict_v5_k3(res)
    res["noise_v5"] = report_v5.noise_counts(reports)
    res["measures_v5"] = report_v5.measures(reports)
    th3 = (res.get("thresholds") or {}).get("K3") or {}
    for g in res["groups"]:
        if th3.get(tag_v5(g)) != V5R.THRESHOLDS_K3[tag_v5(g)]:
            refuse(f"thresholds.json K3 {tag_v5(g)} is {th3.get(tag_v5(g))}, not the v5 K3 threshold "
                   f"{V5R.THRESHOLDS_K3[tag_v5(g)]}")
    regroup(res, lambda g, level: THRESHOLDS_V5[tag_v5(g)] if level == "K0" else V5R.THRESHOLDS_K3[tag_v5(g)])
    for g, v in res["groups"].items():
        v["K0"]["threshold"], v["K3"]["threshold"] = THRESHOLDS_V5[tag_v5(g)], V5R.THRESHOLDS_K3[tag_v5(g)]
    res["family"] = family_of(res["groups"])
    res["thresholds_v5"] = dict(K0=THRESHOLDS_V5, K3=V5R.THRESHOLDS_K3)
    return rt(res)


def layer_k3_v5(res, r, rep, v5status, v5_sealed=None):
    """The K3 level (decision of 2026-11-29): an official level, counted apart from K0. A K3 candidate has room_K3 in
    its SEALED prediction (stage D, before any network run) and the frozen v5 eligibility (for NOT1 and ANDOR3 the v5
    eligibility is the kernel's K0 eligibility). analysis.py's K3 row is the starting point; R1 is then applied, per
    noisy round, on report_v5's dates (the same sealed ranges as N0, the 50 ns guard as is):
    - a round with a recorded arrival out of its sealed range has its letters NOT judged;
    - refuted as soon as a round in range refutes (a differing letter, or stopped by its own check with no arrival out
      of range), even when another round is out of range;
    - otherwise premise violated, not counted, published at the top, when at least one round is out of range;
    - otherwise analysis.py's row stands: held when the three rounds completed and agree, not completed when a round is
      missing, an agreement under a seal defect counting for nothing.
    v5_rules.verdict_table_k3 decides the same from the same inputs (verdict_v5), or the analysis refuses."""
    name, k3 = r["instance"], dict(r.get("K3") or {})
    room = bool((r.get("stage_d") or {}).get("room_K3"))
    rounds = {}
    for n in (1, 2, 3):
        rr, c = rep["rounds"].get(f"N{n}") or {}, (r.get("comparisons") or {}).get(f"C{n}") or {}
        rounds[f"N{n}"] = dict(arrivals_in_range=rr.get("arrivals_in_range"), out_of_range=rr.get("arrivals_in_range") is False,
                               outside=rr.get("outside"), dates=rr.get("arrivals"), verdict=c.get("verdict"),
                               stopped_by_own_check=bool(c.get("stopped_by_own_check")))
    refuting = [k for k, x in rounds.items() if not x["out_of_range"] and (x["stopped_by_own_check"] or x["verdict"] == "refuted")]
    out = [k for k, x in rounds.items() if x["out_of_range"]]
    cells = ((v5_sealed or {}).get("eligibility") or {}).get("cells") or {}
    mins = [x.get("min_ns") for x in cells.values() if isinstance(x, dict) and x.get("min_ns") is not None]
    r["v5"]["K3"] = dict(room_K3=room, candidate=room and v5status != "ineligible", rounds=rounds,
                         refuting_rounds=refuting, rounds_out_of_range=out,
                         min_F_margin_ns=min(mins) if mins else None)
    if v5status == "ineligible":
        r["K3"] = dict(counted=False, not_eligible_v5=True)
        return
    if not room:
        return                                            # observed only, no claim: analysis.py's row (not counted)
    if refuting:
        k3.update(counted=True, refuted=True)
        k3.pop("stopped_by_own_check", None)
        if not any(rounds[k]["verdict"] == "refuted" for k in refuting):
            k3["stopped_by_own_check"] = True
        if out:
            k3["rounds_out_of_range"] = out
            res.setdefault("machines_attention", []).append(
                f"REFUTED AT K3 WITH A ROUND OUT OF RANGE: {name} on {r['machine']}: refuted by {', '.join(refuting)}; "
                f"{', '.join(out)} out of its sealed range (its letters not judged). A premise violation in one round "
                f"never erases a refutation observed in another")
        r["K3"] = k3
    elif out:
        r["K3"] = dict(counted=False, premise_violated=True, rounds_out_of_range=out,
                       **({"seal_defect": True} if k3.get("seal_defect") or k3.get("not_sealed") else {}))
        res.setdefault("machines_attention", []).append(
            f"PREMISE VIOLATED AT K3: {name} on {r['machine']}: noisy round(s) {', '.join(out)} with an arrival outside "
            f"the sealed range ({sum(len(rounds[k]['outside'] or []) for k in out)} out of range), letters not judged. "
            f"Dates first: premise violated at K3, so it does NOT enter the group's K3 refutation count; not counted; "
            f"published first, in full under counts K3 premise_violated")


def v5_invariant_reports(res, reports):
    """The analysis's own check (it refuses on any breach): every instance's v5 status, its K0, and the report the
    measures and the noise report read, say the same thing."""
    by = {x["instance"]: x for x in reports}
    bad = []
    for r in res["instances"]:
        v5, k0, n = r.get("v5"), r.get("K0") or {}, r["instance"]
        if v5 is None:
            continue
        st, x = v5.get("status"), by.get(n)
        if x is None:
            bad.append(f"{n}: no report for the measures")
            continue
        if st == "ineligible" and not k0.get("not_eligible_v5"):
            bad.append(f"{n}: v5 ineligible but K0 {k0}")
        if st == "premise_violated" and not k0.get("premise_violated"):
            bad.append(f"{n}: v5 premise violated but K0 {k0}")
        if st in ("eligible", "not established") and (k0.get("not_eligible_v5") or k0.get("premise_violated")):
            bad.append(f"{n}: v5 {st} but K0 {k0}")
        if st == "not established":
            if v5.get("eligible") is not None or x.get("eligible") is not None or x.get("designated_noisy") is not None:
                bad.append(f"{n}: v5 not established, but an eligibility or a designation is used")
            if any(t["cause"] != report_v5.FAILURE for t in x.get("targeted") or []):
                bad.append(f"{n}: v5 not established, but its targeted reads are not counted as a failure")
        else:
            if bool(x.get("eligible")) != (st in ("eligible", "premise_violated")):
                bad.append(f"{n}: v5 {st} but the measures read eligible={x.get('eligible')}")
            if x.get("designated_noisy") != v5.get("designated_noisy"):
                bad.append(f"{n}: v5 designation {v5.get('designated_noisy')} but the noise report reads {x.get('designated_noisy')}")
    if bad:
        refuse("the v5 rows and the reports disagree: " + "; ".join(bad[:10]))


def v5_invariant_counts(res):
    """The analysis's own check (it refuses on any breach), at K0 and at K3: every instance's level row and v5 status,
    against the counts row it is filed in and the group lists."""
    bad = []
    for (g, levels), lv in ((x, lv) for x in res["counts"].items() for lv in ("K0", "K3")):
        c = levels[lv]
        filed = {}
        for row in ROWS_V5:
            for x in c[row]["list"]:
                filed.setdefault(x if isinstance(x, str) else x["instance"], []).append(row)
        grp = res["groups"][g][lv]
        for r in (r for r in res["instances"] if r["group"] == g):
            n, k0, st = r["instance"], r.get(lv) or {}, (r.get("v5") or {}).get("status")
            rows = filed.get(n, [])
            if len(rows) != 1:
                bad.append(f"{n}: filed in {rows}")
                continue
            want = ("not_eligible_v5" if k0.get("not_eligible_v5") else "premise_violated" if k0.get("premise_violated")
                    else "not_sealed" if k0.get("not_sealed") else None)
            if want and rows[0] != want:
                bad.append(f"{n}: {lv} {k0} filed under {rows[0]}")
            if st == "ineligible" and rows[0] != "not_eligible_v5" or (
                    lv == "K0" and st == "premise_violated" and rows[0] != "premise_violated"):
                bad.append(f"{n}: v5 {st} filed under {lv} {rows[0]}")
            k3v = (r.get("v5") or {}).get("K3") or {}
            if lv == "K3" and k3v.get("candidate") and not (r.get("K3") or {}).get("not_sealed"):
                pv = bool(k3v.get("rounds_out_of_range")) and not k3v.get("refuting_rounds")
                if pv != (rows[0] == "premise_violated") or bool(k3v.get("refuting_rounds")) != (
                        rows[0] in ("refuted", "refuted_stopped_by_own_check")):
                    bad.append(f"{n}: K3 rounds {k3v.get('refuting_rounds')} refuting, {k3v.get('rounds_out_of_range')} "
                               f"out of range, filed under {rows[0]}")
            if bool(k0.get("counted") and k0.get("refuted")) != (n in grp["refuted_instances"]):
                bad.append(f"{n}: {lv} {k0} against the group's refuted list")
            if bool(k0.get("not_sealed")) != (n in grp["not_sealed"]):
                bad.append(f"{n}: {lv} {k0} against the group's not_sealed list")
    if bad:
        refuse("the v5 rows and the tables disagree: " + "; ".join(bad[:10]))


def verdict_input(r):
    """One instance as v5_rules.verdict_table reads it (ADAPTER.md K), from analysis.py's row and the v5 layer."""
    c0 = (r.get("comparisons") or {}).get("C0") or {}
    if c0.get("stopped_by_own_check"):
        n0, comp = "stopped_by_check", None
    elif c0.get("verdict") in ("agrees", "refuted"):
        n0, comp = "finished", ("held" if c0["verdict"] == "agrees" else "refuted")
    else:
        n0, comp = "failed_to_finish", None
    v5 = r.get("v5") or {}
    # v5 status not established: K0 decides; an N0 that did not complete is "N0_not_finished", as the counts file it
    elig = (bool((r.get("K0") or {}).get("counted")) or n0 not in V5R.COMPLETED_N0
            if v5.get("status") == "not established" else bool(v5.get("eligible")))
    return dict(id=r["instance"], tag=tag_v5(r["group"]), eligible_before_N=elig, N0=n0,
                N0_cause=c0.get("why") or (r.get("K0") or {}).get("why"), premise_violated=v5.get("N0_arrivals_in_range") is False,
                comparison=comp)


def verdict_v5(res):
    """The K0 verdict as v5_rules.verdict_table decides it, on every sealed instance without a seal defect; it must
    agree with the counting of analysis.py's rows as the v5 layer sets them, or the analysis refuses."""
    rows = [r for r in res["instances"] if r.get("v5") is not None and not (r.get("K0") or {}).get("not_sealed")]
    vt = V5R.verdict_table([verdict_input(r) for r in rows])
    counted_rows = sorted(r["instance"] for r in rows if (r.get("K0") or {}).get("counted"))
    excluded = {x["id"] for x in vt["excluded"]}
    counted_vt = sorted(r["instance"] for r in rows if r["instance"] not in excluded)
    if counted_rows != counted_vt:
        refuse(f"the v5 verdict (v5_rules.verdict_table) and the counted rows differ: {counted_vt} vs {counted_rows}")
    for r in rows:
        if r["instance"] in counted_rows and bool(r["K0"].get("refuted")) != (verdict_input(r)["N0"] == "stopped_by_check"
                                                                              or verdict_input(r)["comparison"] == "refuted"):
            refuse(f"{r['instance']}: refuted differs between the v5 verdict and analysis.py's row")
    return vt


def verdict_input_k3(r):
    """One instance as v5_rules.verdict_table_k3 reads it, from analysis.py's comparisons and the v5 K3 rounds."""
    v5 = r.get("v5") or {}
    comps = r.get("comparisons") or {}
    k3v = v5.get("K3") or {}
    est = v5.get("status") != "not established"
    rounds = {}
    for n in (1, 2, 3):
        c = comps.get(f"C{n}") or {}
        rounds[f"N{n}"] = dict(
            status="stopped_by_check" if c.get("stopped_by_own_check") else
            "finished" if c.get("verdict") in ("agrees", "refuted") else "not_completed",
            out_of_range=bool(est and ((k3v.get("rounds") or {}).get(f"N{n}") or {}).get("out_of_range")),
            comparison={"agrees": "held", "refuted": "refuted"}.get(c.get("verdict")))
    return dict(id=r["instance"], tag=tag_v5(r["group"]), room_K3=bool((r.get("stage_d") or {}).get("room_K3")),
                eligible_before_N=(v5.get("status") != "ineligible"), rounds=rounds)


def verdict_v5_k3(res):
    """The K3 verdict as v5_rules.verdict_table_k3 decides it (R1), on every sealed instance whose K3 is not an
    agreement under a seal defect; it must agree with the K3 rows, counted, refuted and premise violated, or the analysis
    refuses."""
    rows = [r for r in res["instances"] if r.get("v5") is not None and not (r.get("K3") or {}).get("not_sealed")]
    vt = V5R.verdict_table_k3([verdict_input_k3(r) for r in rows])
    for r in rows:
        k3, w = r.get("K3") or {}, (vt["instances"].get(r["instance"]) or {}).get("word")
        row_word = ("refuted" if k3.get("counted") and k3.get("refuted") else "held" if k3.get("counted") else
                    "premise_violated" if k3.get("premise_violated") else None)
        if row_word in ("held", "refuted", "premise_violated") or w in ("held", "refuted", "premise_violated"):
            if row_word != w:
                refuse(f"{r['instance']}: K3 {row_word} in the row but {w} by v5_rules.verdict_table_k3")
    return vt


def rehearsal2_k3_of(res, draw, wave_ran):
    """R2's input, from the seals only (no letter, no network run): per XOR3 instance of the rehearsal draw, its index
    in the draw (1..32), its frozen v5 eligibility and its room_K3, both from its sealed prediction."""
    idx = {s: k for k, s in enumerate(draw["groups"].get("XOR3") or [], start=1)}
    seals = [dict(index=idx[r["seed"]], instance=r["instance"], eligible=(r.get("v5") or {}).get("eligible") is True,
                  room_K3=bool((r.get("stage_d") or {}).get("room_K3")))
             for r in res["instances"] if tag_v5(r["group"]) == "XOR3" and r.get("seed") in idx]
    out = V5R.rehearsal2_k3(seals, wave_ran)
    out.update(wave_ran=wave_ran, candidates=sorted(x["instance"] for x in seals if x["eligible"] and x["room_K3"]))
    out["counted_at_K3"] = [dict(instance=r["instance"], K3=r["K3"],
                                 min_F_margin_ns=((r.get("v5") or {}).get("K3") or {}).get("min_F_margin_ns"),
                                 dates_per_round={k: x.get("dates") for k, x in
                                                  (((r.get("v5") or {}).get("K3") or {}).get("rounds") or {}).items()})
                            for r in res["instances"] if tag_v5(r["group"]) == "XOR3" and (r.get("K3") or {}).get("counted")]
    return out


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
                elif x.get("premise_violated") and lv == "K3":
                    k3v = (r.get("v5") or {}).get("K3") or {}
                    row["premise_violated"].append(dict(instance=name, rounds_out_of_range=x.get("rounds_out_of_range"),
                                                        outside={k: (k3v.get("rounds") or {}).get(k, {}).get("outside")
                                                                 for k in x.get("rounds_out_of_range") or []},
                                                        enters_refutation_count=False))
                elif x.get("premise_violated"):
                    row["premise_violated"].append(dict(instance=name, outside=(r.get("v5") or {}).get("N0_outside"),
                                                        stopped_by_own_check=bool(x.get("stopped_by_own_check")),
                                                        enters_refutation_count=False))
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
    v5_invariant_counts(res)
    for g, v in res["counts"].items():
        for lv in ("K0", "K3"):
            if v[lv]["counted"] != res["groups"][g][lv]["counted"]:
                refuse(f"the counts of {g} {lv} differ from the verdict's: {v[lv]['counted']} vs "
                       f"{res['groups'][g][lv]['counted']}")
    return rt(res)


_REGEN_V5 = {}                                           # (root, instance) -> the regenerated prediction, when it differs
V5_CODE_ENTRIES = ("stage_d7.py", "arrival_bound.py", "eligibility_v5.py")


def regen_d6(args, t, env):
    """`stage_d6.py predict` into the fresh folder t (args built by regenerate_v5); None, or why it failed."""
    r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, env=env)
    if r.returncode or not (t / "prediction.json").exists():
        return "regeneration failed: " + r.stderr.strip().replace(str(t), "<scratch>")[-300:]
    return None


def regenerate_v5(R, name, plan, status, kernel_build, seal_rel):
    """Listed change 7: the v5 seal check. The seal is V5/prediction.json (stage_d7 augment of D/prediction.json).
    1. analysis.py's two checks of the sealed prediction's code and kernel fields;
    2. the seal without its v5 field and without the entries stage_d7 adds to `code` is D/prediction.json, byte for
       byte (stage_d.canon);
    3. `stage_d6.py predict` on the instance's D/record.json, in a fresh folder, gives D/prediction.json byte for byte;
    4. `stage_d7.py augment` on that regenerated prediction, in a fresh folder, gives the seal byte for byte: the
       eligibility, the sealed ranges, the announced letters and the designation are recomputed, not read;
    5. V5/prediction.json is the seal byte for byte.
    Returns (ok, why)."""
    import stage_d
    d = R.path / name
    sealed = R.bytes(seal_rel)
    pred = json.loads(sealed)
    names6, kernel = "stage_d6.py" in pred.get("code", {}), "kernel" in pred
    if names6 and not kernel:
        return False, "the sealed prediction names stage_d6.py but has no kernel field"
    if kernel and not names6:
        return False, "the sealed prediction has a kernel field but does not name stage_d6.py"
    if "v5" not in pred:
        return False, "the sealed prediction has no v5 field (launch_v5 seals V5/prediction.json)"
    if not R.exists(f"{name}/D/record.json") or not R.exists(f"{name}/D/prediction.json"):
        return False, "no stage-D record or prediction"
    dpred = R.bytes(f"{name}/D/prediction.json")
    base = {k: v for k, v in pred.items() if k != "v5"}
    base["code"] = {k: v for k, v in pred["code"].items() if k not in V5_CODE_ENTRIES}
    if stage_d.canon(base) != dpred:
        return False, "the seal without its v5 fields is not D/prediction.json"
    spec = HERE / plan["groups"][status["group"]]["spec"]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for f in ("record.json", "overlay_d.json"):
            shutil.copyfile(R.file(f"{name}/D/{f}"), t / f)
        args = [PY, "-B", str(HERE / "stage_d6.py"), "predict", str(spec), str(t), f"rule={pred.get('testError_rule', 'one-port')}"]
        inv = None
        if (d / "inv" / "inverter_gate.json").exists():
            (t / "inv").mkdir()
            shutil.copyfile(R.file(f"{name}/inv/inverter_gate.json"), t / "inv" / "inverter_gate.json")
            inv = t / "inv" / "inverter_gate.json"
            args.append(f"inverters={inv}")
        env = {k: os.environ[k] for k in REGEN_ENV if k in os.environ}       # B11: a minimal environment
        env["LAYERED_KERNEL_BUILD"] = str(kernel_build)
        if status.get("env_sha256"):
            env["LAYERED_ENV_SHA256"] = status["env_sha256"]
        why = regen_d6(args, t, env)
        if why:
            return False, why
        if (t / "prediction.json").read_bytes() != dpred:
            a, b = json.loads((t / "prediction.json").read_bytes()), json.loads(dpred)
            return False, f"stage_d6 regeneration differs from D/prediction.json in {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))}"
        args = [PY, "-B", str(HERE / "stage_d7.py"), "augment", str(spec), str(t), str(t / "V5")] + \
            ([f"inverters={inv}"] if inv else [])
        r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, env=env)
        if r.returncode or not (t / "V5" / "prediction.json").exists():
            return False, "v5 regeneration failed: " + (r.stderr + r.stdout).strip().replace(str(t), "<scratch>")[-300:]
        again = (t / "V5" / "prediction.json").read_bytes()
    if again != sealed:
        a = json.loads(again)
        _REGEN_V5[(str(R.path), name)] = a                 # the regenerated v5 prediction, for layer_v5 (I4)
        keys = sorted(k for k in set(a) | set(pred) if a.get(k) != pred.get(k))
        sub = sorted(k for k in set(a.get("v5", {})) | set(pred.get("v5", {})) if a.get("v5", {}).get(k) != pred.get("v5", {}).get(k))
        return False, f"regenerated v5 prediction differs from the seal in {keys}" + (f" (v5: {sub})" if sub else "")
    if R.bytes(f"{name}/V5/prediction.json") != sealed:
        return False, "V5/prediction.json differs from its seal"
    return True, None


def layer_seals(M, times_src, kernel_build, th, campaign, rule, outdir, logs):
    """Listed change 7: analysis.py's layer_seals, copied unchanged except for three things: the seal check is
    regenerate_v5 (which includes the D/prediction.json and V5/prediction.json checks) in place of regenerate and the
    D/prediction.json comparison; r["seal"] also records regeneration_state ("identical", "different" or "failed"), which
    layer_v5 reads; and the ls-remote source is described as "an ls-remote log"."""
    rows, observed, failed, controls, envs, defects = [], [], [], dict(U=[], duplicate=[], S=[], cross_machine_duplicates=[]), {}, []
    by_inst = {}
    for machine, m in M.items():
        R, plan = m["R"], m["plan"]
        if R is None:                                    # D8: a machine of the expected plans with no root
            for name, group, seed in home_instances(plan):
                rows.append(dict(instance=name, group=group, seed=seed, machine=machine, not_run=True,
                                 why="no root for this machine", K0=dict(counted=False), K3=dict(counted=False)))
            continue
        envs[machine] = env_section(R)
        res = analyze_root(R, plan, machine, campaign)
        for r in res["instances"]:
            r["machine"] = machine
            if r.get("stage_d") is not None:
                status = R.json(f"{r['instance']}/status.json")
                seal_rel, why0 = r["seal_folder"]["file"], r["seal_folder"]["why"]
                if seal_rel is None:
                    ok1, why1 = False, why0
                else:
                    ok1, why1 = regenerate_v5(R, r["instance"], plan, status, kernel_build, seal_rel)   # change 7
                    if campaign:                              # B6
                        p = json.loads(R.bytes(seal_rel))
                        if "stage_d6.py" not in p.get("code", {}) or p.get("testError_rule") != rule:
                            refuse(f"{machine} {r['instance']}: the sealed prediction does not name "
                                   f"stage_d6.py with the template's testError_rule {rule!r}")
                if seal_rel is None:
                    ok2, det2 = False, dict(why="no valid seal")
                else:
                    ok2, det2 = seal_log(R, r["instance"], plan, status, logs, times_src, campaign, outdir)
                state = "identical" if ok1 else ("different" if (str(R.path), r["instance"]) in _REGEN_V5 else "failed")
                r["seal"] = dict(regenerated_identical=ok1, regeneration_state=state, regeneration_why=why1, log_ok=ok2,
                                 log=det2)
                if not (ok1 and ok2):
                    defects.append(dict(machine=machine, instance=r["instance"], regenerated=why1 or "identical",
                                        log=det2.get("why") or "ok"))
                    for level in ("K0", "K3"):
                        seal_defect(r, level)
            rows.append(r)
            if not r.get("not_run"):
                by_inst[r["instance"]] = (machine, r)
        observed += [dict(o, machine=machine) for o in res["observed_only"]]
        failed += [dict(f, machine=machine) for f in res["run_failed"]]
        for c in ("U", "duplicate", "S"):
            controls[c] += [dict(x, machine=machine) for x in res["controls"][c]]
    # omission visibility: a planned instance with no result, looked up in its machine's seal log
    attention = []
    for machine, m in M.items():
        sp_ = m["plan"].get("seal_push") or {}
        if not sp_ or sp_.get("dry"):
            continue
        nr = [r for r in rows if r["machine"] == machine and r.get("not_run")]
        if not nr and m["R"] is not None and m["R"].finished:
            continue
        lines, tm, err = log_for(sp_, logs, times_src, campaign, outdir)
        for r in nr:
            mine = [x for x in lines if x["instance"] == r["instance"]]
            r.update(sealed_in_log=bool(mine) if err is None else None, seal_log_lines=len(mine),
                     pushed_utc=[tm.get(x["commit"]) for x in mine], seal_log_error=err)
            if mine:
                r["why"] = "sealed, no result given"
        if m["R"] is None or not m["R"].finished:
            attention.append(f"{'no root' if m['R'] is None else 'root not finished'}: {machine} "
                             f"({len(lines)} seal lines on {sp_['branch']}{'; the log cannot be read: ' + err if err else ''})")
    for machine, m in M.items():
        if m["R"] is None:
            continue
        for dx in sorted(m["R"].path.glob("DUPX_*")):
            name = dx.name[len("DUPX_"):]
            entry = dict(instance=name, duplicate_machine=machine)
            if name not in by_inst:
                entry["why"] = "original instance not in the analysed OUTROOTs"
            elif by_inst[name][1].get("unverified") or f"{dx.name}/N0/noisy_record.json" not in m["R"].verified:
                entry["why"] = "the original or the duplicate is under no verified manifest"
            else:
                om = by_inst[name][0]
                entry.update(original_machine=om, **{f"{k_}_identical": v for k_, v in
                                                     same_n0(M[om]["R"], f"{name}/N0", m["R"], f"{dx.name}/N0").items()})
            controls["cross_machine_duplicates"].append(entry)
    groups = {}
    allgroups = sorted({g for m in M.values() for g in m["plan"]["groups"]})
    for g in allgroups:
        rs = [r for r in rows if r["group"] == g]
        out = dict(instances=len(rs), eligible_K0=sum(1 for r in rs if (r.get("stage_d") or {}).get("eligible_K0")),
                   room_K3=sum(1 for r in rs if (r.get("stage_d") or {}).get("room_K3")))
        for level in ("K0", "K3"):
            counted = [r for r in rs if (r.get(level) or {}).get("counted")]
            ref = sorted(r["instance"] for r in counted if r[level]["refuted"])
            out[level] = dict(counted=len(counted), refuted_instances=ref, threshold=th[level][g],
                              verdict=word(len(counted), bool(ref), th[level][g]),
                              not_sealed=sorted(r["instance"] for r in rs if (r.get(level) or {}).get("not_sealed")))
        mr = [r for r in rs if r.get("max_rule_comparison")]
        out["max_rule_comparison_counts_for_nothing"] = dict(
            eligible_K0=sum(1 for r in mr if r["max_rule_comparison"]["eligible_K0"]),
            room_K3=sum(1 for r in mr if r["max_rule_comparison"]["room_K3"]),
            room_only_under_one_port=sorted(r["instance"] for r in mr if r["stage_d"]["room_K3"] and not r["max_rule_comparison"]["room_K3"]))
        groups[g] = out
    rows.sort(key=lambda r: (r["group"], r["seed"]))
    if times_src.startswith("lsremote:"):
        lp = Path(times_src.split(":", 1)[1])
        src_desc = dict(source="lsremote (an ls-remote log; first-seen times, upper bounds of the push times)",
                        log=lp.name, log_sha256=sha(lp) if lp.exists() else None)
    else:
        src_desc = dict(source={"github": "GitHub repository activity API (push timestamps; push and branch_creation "
                                          "items only; every item saved in activity/)",
                                "bare": "local bare repository post-receive log"}.get(times_src, times_src))
    stopped = [dict(machine=r["machine"], instance=r["instance"], round=k, status=c.get("why"))
               for r in rows for k, c in sorted((r.get("comparisons") or {}).items()) if c and c.get("stopped_by_own_check")]
    return rt(dict(times_source=src_desc, machines=len(M), machines_attention=attention, stopped_by_own_check=stopped,
                   env={m: (None if e is None else dict(static_sha256=e["static_sha256"], env_json_sha256=e["env_json_sha256"]))
                        for m, e in envs.items()},
                   groups=groups, family=family_of(groups), seal_defects=defects, observed_only=observed, run_failed=failed,
                   controls=controls, instances=rows, thresholds=dict(K0=th["K0"], K3=th["K3"])))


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
        if V5R.must_be_pinned_refusal(set(pinned), set(pc["mismatched"])):
            refuse(f"{mode} mode: " + V5R.must_be_pinned_refusal(set(pinned), set(pc["mismatched"])))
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
    if mode == "rehearsal" and "draw" in kw:              # R2, from the seals
        wave_ran = any(k in wave for k in by)
        res["rehearsal2_K3"] = rehearsal2_k3_of(res, draw, wave_ran)
        r2 = res["rehearsal2_K3"]
        if r2["wave_required_by_K3"] and not wave_ran:
            notice.append(f"R2: {r2['first_20']} K3 candidate(s) among the first 20 XOR3 (fewer than "
                          f"{V5R.REHEARSAL2_K3_MIN}): the complementary wave is required by the K3 rule, and no wave root "
                          f"is present")
        if r2["verdict"]:
            notice.append(f"REHEARSAL 2: {r2['verdict']} (R2: {r2['total']} K3 candidate(s), fewer than "
                          f"{V5R.REHEARSAL2_K3_MIN})")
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
