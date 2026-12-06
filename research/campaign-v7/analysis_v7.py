"""Campaign v7: the two-arm analysis (draft Appendix C). The rules are pure functions over per-seed FACTS; `facts_of`
builds the facts of one pair from its folder with v6's code, imported unchanged (seal.load, compare_d2.observed and
differences, report_v5.ranges_of, arrival_bound.check_record); `analyse` applies the rules to every drawn seed.

  analysis_v7.py SEEDS.json ROOT [ROOT ...] OUT.json [kernel_build=DIR] [text_commit=SHA] [draw=F] [excluded=F]
      ROOT: a machine's OUTROOT, or a published tree (checks_v7.fetch_published); SEEDS.json: {"seeds": [...]}
  analysis_v7.py published REMOTE MODE OUT.json [kernel_build=DIR] [text_commit=SHA]
      E.4's one command: a fresh clone of every evidence branch of MODE on REMOTE, then the analysis of the published
      records alone (the seeds: the draw's, else the records' plans); the same RESULTS.json as from the OUTROOTs. The
      draw is the published one (draws/DRAW_<MODE>.json in this tree), the exclusion list the code's own
      (excluded_v7 build final); the only local input is the Lean kernel build, pinned by P-39 (kernel_build=);
      TEXT_COMMIT is the final text's commit (C.10's text check, against frozen_text_commit)

THE INPUTS (E.4): only what is published: each pair's status (the last status/<stage>.json, or the local status.json:
the same facts), its calibration records, seals, stage D, D4 and network run records; each machine's RECORD.json,
record commit and PREFLIGHT.json; U_STATUS.json and the U runs. From PLACEHOLDERS.json: eps (P-1, the total, checked
against its components when P-1f is "sum"), tau (P-2), the unit conversion (P-14) and the pinned nominal table (P-36,
its sha256 checked): the budget (D.2) and the nominal predictor (C.5) are computed once they are set.

ALSO REPORTED: the calibration cost per pair and in total (A.9: reads, nominal, fractional and skipped writes, slots,
simulated time, wall and CPU time); the D4 rule (C.7, v6 A.9: the audited maximum against the sealed bound, every
sealed arm regated when it is above, a held arm that loses its margin fails with "check failed", "premise flagged
(D4)"; D4* is the maximum over both arms and every audited seed, every sealed arm regated at it with its own eta_K3
and testError rule); the controls U and S (B.1, v6 A.5 and A.10, outside the claim); the global checks of C.10 (checks_v7: one
record, draw, pins, limits, text, seal regeneration), each failed one leaving the claim "not established", and the
per-arm checks (seal verification and regeneration, order, reruns, the boundary audit), each failing its arm.

THE FACTS of one arm of one seed (dict):
  seal          True when the arm's chain (deck, inverters, calib, D, v5, seal) is done; chain_cause otherwise
  eligible      the v6 eligibility of the arm's sealed prediction (A.2: kernel K0, margin rule, bound (a))
  room          room_K3 of the sealed prediction
  trim_refused  [reasons]: the A.6 conditions met (self-trim arm only; empty for the sham arm)
  runs          {N0..N3: run facts}: step (status of the driver step: done, failed, timeout, interrupted, "interrupted
                beyond the D-5 limit", "rerun audit failed", missing), why (the driver's reason), record_status (the record's status), own_check (the record's own check stopped it),
                outside [(port, slot)] (arrivals out of their sealed ranges), diffs (compare_d2.differences against
                the arm's K0 seal, None when not compared), lessons (the record's lessons), tests (its test slots)
  checks        [problems] of the blocking checks for the arm (boundary audit A.8, replay equality, ...)

C.1 HOLDS, C.2 the failure category (the first that applies, in the draft's order), C.3 the primary table over every
drawn seed (both levels; K0 alone and K3 alone as descriptions), the claim (60/60), the exact one-sided McNemar test
(alpha 0.05; "not defined" when b + c = 0) and the one-sided 95 % Clopper-Pearson upper bound on the self-trim failure
rate; C.4.1 conformity to the K0 seal (paired table, McNemar, per-run shares); C.4.2 the restricted comparison
(descriptive); C.4.3 letters against outputs (descriptive).
"""
from fractions import Fraction
import json
import math
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(HERE))
import checks_v7  # noqa: E402

ARMS = ("selftrim", "sham")
RUNS = ("N0", "N1", "N2", "N3")
NOISY = ("N1", "N2", "N3")
N_PAIRS = 60
ALPHA = Fraction(5, 100)
CATEGORIES = ("not eligible", "no room at K3", "trim not applicable", "stage D failed",
              "interrupted beyond the D-5 limit", "rerun audit failed", "simulator failure", "timeout", "stopped by its own check", "arrival out of range", "differs",
              "check failed")
LETTER_CLASSES = ("all agree", "training letters differ only", "a cell bit differs, outputs right",
                  "an output is wrong and a letter differs", "an output is wrong and no letter differs")


# ================================================================================================ one run

def completed(r):
    return bool(r) and r.get("step") == "done" and r.get("record_status") == "done"


def conforms_run(r):
    """The run completed, every word, cell bit and output equals the K0 seal, every arrival in its range (skew slots
    are compared too, as compare_d2 does)."""
    return completed(r) and not r.get("outside") and r.get("diffs") == []


def run_failure(r):
    """The run's own failure category and detail, or None (C.2's order, restricted to one run)."""
    r = r or {}
    st = r.get("step")
    if st in ("interrupted beyond the D-5 limit", "rerun audit failed"):
        return st, r.get("why")
    if st in (None, "missing"):
        return "check failed", "run not started"
    if st == "interrupted":
        return "check failed", "interrupted without its mandatory rerun (C.8)"
    if st == "timeout":
        return "timeout", None
    if r.get("own_check"):
        return "stopped by its own check", r.get("record_status")
    if st != "done" or r.get("record_status") != "done":
        return "simulator failure", r.get("record_status") or st
    if r.get("outside"):
        return "arrival out of range", r["outside"][0]
    if r.get("diffs") is None:
        return "check failed", "not compared"
    if r["diffs"]:
        return "differs", first_difference(r)
    return None


# ================================================================================================ C.1, C.2

def category(f, arm):
    """The arm's failure category (C.2: the first that applies) with its detail, or (None, None) when it holds."""
    if f.get("seal") and not f.get("eligible"):
        return "not eligible", None
    if f.get("seal") and not f.get("room"):
        return "no room at K3", None
    if arm == "selftrim" and f.get("trim_refused"):
        return "trim not applicable", f["trim_refused"][0]
    if not f.get("seal"):
        return "stage D failed", f.get("chain_cause")
    per = {n: run_failure(f.get("runs", {}).get(n)) for n in RUNS}
    for cat in CATEGORIES[4:]:
        for n in RUNS:
            if per[n] and per[n][0] == cat:
                return cat, dict(round=n, detail=per[n][1])
    if f.get("checks"):
        return "check failed", f["checks"][0]
    if f.get("d4_flagged"):                          # C.7 / v6 A.9: a held arm that loses its margin no longer counts
        return "check failed", f"premise flagged (D4) at {', '.join(f['d4_flagged'])}"
    return None, None


def holds(f, arm):
    return category(f, arm)[0] is None


def holds_k0(f, arm):
    """K0 alone (description): eligible, the trim applicable, N0 conforms, no failed check."""
    if not (f.get("seal") and f.get("eligible")) or (arm == "selftrim" and f.get("trim_refused")) or f.get("checks") \
            or "K0" in (f.get("d4_flagged") or []):
        return False
    return conforms_run(f.get("runs", {}).get("N0"))


def holds_k3(f, arm):
    """K3 alone (description): eligible with room, the trim applicable, N1-N3 each conform, no failed check."""
    if not (f.get("seal") and f.get("eligible") and f.get("room")) or (arm == "selftrim" and f.get("trim_refused")) \
            or f.get("checks") or f.get("d4_flagged"):
        return False
    return all(conforms_run(f.get("runs", {}).get(n)) for n in NOISY)


def conforms(f):
    """C.4.1: a K0 seal (eligible), and N0 and every noisy round completed and equal to the K0 seal, in range."""
    return bool(f.get("seal") and f.get("eligible")) and all(conforms_run(f.get("runs", {}).get(n)) for n in RUNS)


# ================================================================================================ statistics

def mcnemar_one_sided(b, c):
    """Exact one-sided McNemar: P(X >= b), X ~ Binomial(b + c, 1/2); None ("not defined") when b + c = 0."""
    n = b + c
    if n == 0:
        return None
    return Fraction(sum(comb(n, i) for i in range(b, n + 1)), 2 ** n)


def clopper_pearson_upper(f, n, conf=0.95):
    """The exact one-sided upper bound on a rate with F events in N: the p with P(X <= f | n, p) = 1 - conf."""
    if f >= n:
        return 1.0
    a = 1 - conf
    if f == 0:
        return 1 - a ** (1 / n)

    def cdf(p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(f + 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf(mid) > a:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired(pairs):
    """PAIRS: [(selftrim bool, sham bool)] -> the four cells, b, c and the McNemar test."""
    t = dict(both=0, trim_only=0, sham_only=0, neither=0)
    for a, s in pairs:
        t["both" if a and s else "trim_only" if a else "sham_only" if s else "neither"] += 1
    p = mcnemar_one_sided(t["trim_only"], t["sham_only"])
    return dict(table=t, n=len(pairs),
                mcnemar_one_sided=dict(b=t["trim_only"], c=t["sham_only"], p=None if p is None else str(p),
                                       p_float=None if p is None else float(p),
                                       result="not defined" if p is None else
                                       ("significant" if p <= ALPHA else "not significant"), alpha=str(ALPHA)))


# ================================================================================================ C.4.3

def letter_slots(lessons):
    """{(word key, letter index): slot}: the j-th lesson (by slot) of a (layer, cell, group) is letter j."""
    by = {}
    for x in sorted(lessons or [], key=lambda x: x["slot"]):
        by.setdefault(f"{x['layer']}/{x['cell']}/{x['group']}", []).append(x["slot"])
    return {(k, j): s for k, v in by.items() for j, s in enumerate(v)}


def first_difference(r):
    """The first difference of a run (smallest slot), for C.2's detail."""
    d = r.get("diffs") or []
    if not d:
        return None
    ls, tests = letter_slots(r.get("lessons")), r.get("tests") or {}

    def slot(x):
        if x["what"] == "letter":
            return ls.get((x["key"], x["position"]), 10 ** 9)
        if x["what"] in ("cell", "output"):
            return tests.get(str(x["pattern"]), 10 ** 9)
        return x.get("slot", 10 ** 9)
    x = min(d, key=lambda x: (slot(x), x["what"]))
    return dict(x, slot=None if slot(x) == 10 ** 9 else slot(x))


def letter_class(r, top_cell):
    """C.4.3: one class for a completed run against its arm's K0 seal, and the first differing letter / cell bit."""
    d = [x for x in r["diffs"] if x["what"] != "skew"]
    letters = [x for x in d if x["what"] in ("letter", "word")]
    cells = [x for x in d if x["what"] == "cell"]
    out_wrong = any(x["what"] == "output" for x in d) or any(x["cell"] == top_cell for x in cells)
    if not d:
        cls = 0
    elif not out_wrong and not cells:
        cls = 1
    elif not out_wrong:
        cls = 2
    elif letters:
        cls = 3
    else:
        cls = 4
    res = dict(cls=LETTER_CLASSES[cls], output_wrong=out_wrong)
    if letters:
        ls = letter_slots(r.get("lessons"))
        firsts = [x for x in letters if x["what"] == "letter"]
        if firsts:
            x = min(firsts, key=lambda x: ls.get((x["key"], x["position"]), 10 ** 9))
            layer, cell, group = x["key"].split("/")
            res["first_letter"] = dict(layer=int(layer), cell=f"c{layer}_{cell}", group=int(group), index=x["position"],
                                       slot=ls.get((x["key"], x["position"])),
                                       direction=f"sealed {x['predicted']} observed {x['observed']}")
        else:
            res["first_letter"] = dict(word=letters[0]["key"], why="missing word")
    if cls in (2, 4):                                  # classes 3 and 5: the first wrong cell bit
        tests = r.get("tests") or {}
        x = min(cells, key=lambda x: (tests.get(str(x["pattern"]), 10 ** 9), x["cell"])) if cells else None
        if x:
            res["first_cell_bit"] = dict(slot=tests.get(str(x["pattern"])), pattern=x["pattern"], cell=x["cell"])
    return res


def letters_vs_outputs(facts, top_cell):
    out = {}
    for arm in ARMS:
        tab = {room: {c: 0 for c in LETTER_CLASSES} for room in ("room at K3", "no room at K3")}
        dev = []
        for seed, f in facts.items():
            a = f[arm]
            if not (a.get("seal") and a.get("eligible")):
                continue
            room = "room at K3" if a.get("room") else "no room at K3"
            for n in RUNS:
                r = a.get("runs", {}).get(n)
                if not completed(r) or r.get("diffs") is None:
                    continue
                lc = letter_class(r, top_cell)
                tab[room][lc["cls"]] += 1
                if lc["cls"] != LETTER_CLASSES[0]:
                    dev.append(dict(seed=seed, run=n, room=room, **lc))
        out[arm] = dict(table=tab, deviating=dev)
    return out


# ================================================================================================ the whole

def analyse_facts(facts, n_pairs=N_PAIRS, top_cell="c3_0", eps_steps=None, tau_steps=None, nominal_words=None, p14=None):
    """FACTS: {seed: {arm: facts}} over EVERY drawn seed (a seed without records has empty facts: a failure).
    EPS_STEPS, TAU_STEPS (D.2) and NOMINAL_WORDS (C.5) come from the completed text; None: reported not computed."""
    import naive
    seeds = sorted(facts)
    rows = {}
    for s in seeds:
        rows[s] = {}
        for arm in ARMS:
            cat, det = category(facts[s][arm], arm)
            rows[s][arm] = dict(holds=cat is None, category=cat, detail=det, d4_flagged=facts[s][arm].get("d4_flagged"),
                                k0=holds_k0(facts[s][arm], arm), k3=holds_k3(facts[s][arm], arm),
                                conforms=conforms(facts[s][arm]))
    held = sum(1 for s in seeds if rows[s]["selftrim"]["holds"])
    fails = len(seeds) - held
    restricted = {}
    for lvl, ok in (("K0", lambda f: f.get("seal") and f.get("eligible")),
                    ("K3", lambda f: f.get("seal") and f.get("eligible") and f.get("room"))):
        both = [s for s in seeds if ok(facts[s]["selftrim"]) and ok(facts[s]["sham"])]
        key = "k0" if lvl == "K0" else "k3"
        runs = ("N0",) if lvl == "K0" else NOISY
        restricted[lvl] = dict(seeds=len(both),
                               paired=paired([(rows[s]["selftrim"][key], rows[s]["sham"][key]) for s in both])["table"],
                               per_round={n: dict(both_conform=sum(1 for s in both if conforms_run(facts[s]["selftrim"]["runs"].get(n))
                                                                   and conforms_run(facts[s]["sham"]["runs"].get(n))),
                                                  agree=sum(1 for s in both if conforms_run(facts[s]["selftrim"]["runs"].get(n))
                                                            == conforms_run(facts[s]["sham"]["runs"].get(n))))
                                          for n in runs},
                               note="selected on 'sealed in both arms': descriptive, no verdict")
    cats = {arm: {c: sum(1 for s in seeds if rows[s][arm]["category"] == c) for c in CATEGORIES} for arm in ARMS}
    return dict(
        format="campaign-v7-analysis/1", seeds=len(seeds), n_pairs=n_pairs,
        complete=len(seeds) == n_pairs,
        primary=dict(paired([(rows[s]["selftrim"]["holds"], rows[s]["sham"]["holds"]) for s in seeds]),
                     held=dict(selftrim=held, sham=sum(1 for s in seeds if rows[s]["sham"]["holds"])),
                     claim="established" if held == n_pairs == len(seeds) else "not established",
                     clopper_pearson_upper_95=clopper_pearson_upper(fails, len(seeds)) if seeds else None,
                     reading="the sham arm fails partly by construction (no room at K3 means no K3 seal, a failure), so "
                             "this test mostly reflects that the trim gives room",
                     k0_alone=paired([(rows[s]["selftrim"]["k0"], rows[s]["sham"]["k0"]) for s in seeds])["table"],
                     k3_alone=paired([(rows[s]["selftrim"]["k3"], rows[s]["sham"]["k3"]) for s in seeds])["table"]),
        categories=cats,
        conformity=dict(paired([(rows[s]["selftrim"]["conforms"], rows[s]["sham"]["conforms"]) for s in seeds]),
                        per_run={arm: {n: sum(1 for s in seeds if facts[s][arm].get("seal") and facts[s][arm].get("eligible")
                                              and conforms_run(facts[s][arm].get("runs", {}).get(n))) for n in RUNS}
                                 for arm in ARMS}),
        restricted=restricted,
        letters_vs_outputs=letters_vs_outputs(facts, top_cell),
        naive_predictors=naive.naive_table(
            [dict(seed=s, arm=arm, run=n, obs=r["obs"], sham_seal=facts[s]["sham"].get("sealed_prediction"))
             for s in seeds for arm in ARMS for n, r in facts[s][arm].get("runs", {}).items()
             if completed(r) and r.get("obs") is not None], nominal_words),
        budget={str(s): {arm: naive.budget_rows(facts[s][arm].get("sealed_cells") or [], eps_steps, tau_steps, p14,
                                                facts[s][arm].get("measured_ln"))
                         for arm in ARMS} for s in seeds} if eps_steps is not None and tau_steps is not None
        else "not computed: eps and tau are placeholders (P-1, P-2)",
        rows={str(s): rows[s] for s in seeds})


# ================================================================================================ A.6 after stage D

def lean_cell(lc):
    p = dict(lc)
    p["gain"] = {int(k): int(v) for k, v in lc["gain"].items()}
    return p


def trim_lean_conditions(pred, plan):
    """A.6's conditions that need the sealed Lean record (decided here, Q5), from the self-trim arm's sealed K0
    lean_cell, with v6's own fit.cell_valid clauses:
    - on EVERY measured cell, a skipped write included (A.5: the centred target applies to every cell), a stop above
      maxWrites at the centred target (clause "0 < stop <= maxWrites");
    - on every both cell trimmed by the plan (a kept write), an equal split that breaks a single-port silent clause or
      the rail (clauses "silent mask (1,)", "silent mask (2,)", "rail port q");
    The trim crossing the threshold (s* < T) is a controller refusal decided on terminal data before any write
    (controller.plan), not judged here. Returns [reasons]; a cell not measured is left to stage D's own categories."""
    sys.path.insert(0, str(LN))
    import fit
    trimmed = {w["group"].split("/")[0] for w in plan.get("writes", [])}
    out = []
    for c in (pred or {}).get("cells", []):
        if not c.get("measured"):
            continue
        p = lean_cell(c["lean_cell"]["K0"])
        _, clauses = fit.cell_valid(p)
        for name, slack in clauses:
            if slack > 0:
                continue
            if "stop ≤ maxWrites" in name:
                out.append(f"{c['cell']}: stop above maxWrites at the centred target ({name})")
            elif c["cell"] in trimmed and p["gate"] == "both" and (name in ("silent mask (1,)", "silent mask (2,)")
                                                                    or name.startswith("rail port")):
                out.append(f"{c['cell']}: the equal split breaks {name}")
    return out


# ================================================================================================ from the records

def run_facts(spec, arm_dir, n, step):
    """One run's facts from ARM_DIR/N<n> and the driver's step record STEP (an unreadable record: not completed)."""
    st = (step or {}).get("status", "missing")
    f = dict(step=st, why=(step or {}).get("why"), record_status=None,
             own_check=False, outside=[], diffs=None, lessons=[], tests={}, obs=None)
    rec_path = Path(arm_dir) / n / "noisy_record.json"
    if not rec_path.is_file():
        return f
    try:
        return _run_facts(f, rec_path, spec, arm_dir, n)
    except (ValueError, KeyError, TypeError, IndexError) as e:              # an unreadable record: not completed
        return dict(f, record_status=f"unreadable record: {e!r}")


def _run_facts(f, rec_path, spec, arm_dir, n):
    sys.path.insert(0, str(LN))
    import analysis
    import arrival_bound
    import compare_d2
    import report_v5
    import seal as sealmod
    import spec as specmod
    rec = json.loads(rec_path.read_text())
    s = specmod.load(spec)
    f.update(record_status=rec.get("status"), own_check=bool(analysis.own_check(rec.get("status"))),
             lessons=rec.get("lessons", []),
             tests={str(specmod.code(tuple(bool(b) for b in rec["slots"][i]["info"]["pattern"]))): i
                    for i in rec.get("tests", [])})
    pred = sealmod.load(Path(arm_dir) / "seal", rec["tag"], rec["seed"])
    rg = report_v5.ranges_of(pred) if pred else None
    if rg is not None:
        f["outside"] = [dict(port=f"{x['cell']}/{x['port']}", slot=x["slot"], round=n)
                        for x in arrival_bound.check_record(rec, rg)["outside"]]
    obs = compare_d2.observed(s, rec)
    f["obs"] = dict(words=obs["words"], cells=obs["cells"])
    if pred and pred.get("prediction") is not None and rec.get("status") == "done":
        f["diffs"] = compare_d2.differences(pred["prediction"], obs)
    return f


def facts_of(pair_dir, spec, boundary=None, status=None):
    """{arm: facts} of one pair folder (campaign_v7.py's layout, local or published). STATUS: the pair's status (the
    local status.json, or the last published status/<stage>.json; read from PAIR_DIR/status.json when not given)."""
    sys.path.insert(0, str(LN))
    import seal as sealmod
    pd = Path(pair_dir)
    status = status if status is not None else json.loads((pd / "status.json").read_text())
    steps = status.get("steps", {})
    plan = json.loads((pd / "calib" / "PLAN.json").read_text()) if (pd / "calib" / "PLAN.json").is_file() else None
    out = {}
    for arm in ARMS:
        chain = ["deck", "inverters", "calib", f"D_{arm}", f"v5_{arm}", f"seal_{arm}"]
        bad = next((c for c in chain if c in steps and steps[c]["status"] != "done") or
                   (c for c in chain if c not in steps and c != "inverters"), None)
        f = dict(seal=bad is None, chain_cause=None if bad is None else f"{bad} {steps.get(bad, {}).get('status', 'not run')}",
                 eligible=None, room=None, trim_refused=[], runs={}, checks=[])
        pred = None
        if bad is None:
            try:
                pred = sealmod.load(pd / arm / "seal", status["tag"], status["seed"])
            except (OSError, ValueError, KeyError):                 # an unreadable seal: no prediction
                pred = None
            v5 = (pred or {}).get("v5") or {}
            f.update(eligible=bool((v5.get("eligibility") or {}).get("eligible")), room=bool((pred or {}).get("room_K3")),
                     sealed_cells=(pred or {}).get("cells"), sealed_prediction=(pred or {}).get("prediction"))
        if plan:
            f["measured_ln"] = {k: math.log(r["crossings"][r["n"] - 1] / r["crossings"][r["n"]])
                                for k, r in plan["groups"].items() if r.get("n") and len(r.get("crossings", [])) > r["n"]}
        if arm == "selftrim" and plan:
            f["trim_refused"] = [f"{k}: {r['refused']}" for k, r in sorted(plan["groups"].items()) if "refused" in r]
            f["trim_refused"] += trim_lean_conditions(pred, plan)
        for n in RUNS:
            step = steps.get(f"{n}_{arm}")
            f["runs"][n] = run_facts(spec, pd / arm, n, step)
        if boundary is not None:
            f["checks"] = list(boundary.get(arm, []))
        out[arm] = f
    return out


def boundary_problems(pair_dir):
    """The boundary audit (A.8) of one pair: {arm: [problems]} (a problem fails both arms' checks when it is in the
    shared calibration). The judged attempts only (C.8): an interrupted attempt's trim log is left out."""
    import boundary_check
    pd = Path(pair_dir)
    cal = pd / "calib"
    try:
        cj = json.loads((cal / "CELLS.json").read_text())
        calib_log = json.loads((cal / "CALIB_ACTIONS.json").read_text())
        plan = json.loads((cal / "PLAN.json").read_text())
        cells, a_train = cj["cells"], cj["a_train"]
    except (OSError, ValueError, KeyError) as e:
        return {a: [f"calibration records unreadable: {e!r}"] for a in ARMS}
    out = {}
    for arm in ARMS:
        trims = []
        for f in sorted((pd / arm).rglob("TRIM_ACTIONS.json")):
            if any(".interrupted" in x for x in f.relative_to(pd).parts):
                continue
            doc = json.loads(f.read_text())
            if doc.get("arm") != arm or doc.get("plan_sha256") != plan.get("sha256"):
                out.setdefault(arm, []).append(f"{f.relative_to(pd)}: arm or plan sha256 differs")
            trims.append(doc)
        ok, bad, _ = boundary_check.check(cells, a_train, calib_log, plan, trims)
        out.setdefault(arm, []).extend(bad)
    return out


# ================================================================================================ A.9: the calibration cost

def calibration_cost(pair_dir, status):
    """A.9 for one pair (reported, no comparison): controller.cost of the calibration's action log and plan (per cell
    and in total: probe reads, nominal, fractional and skipped writes, slots), the simulated time (the end of the last
    slot, from the verification records) and the wall and CPU time of the calibration step."""
    import controller as C
    pd = Path(pair_dir)
    try:
        actions = json.loads((pd / "calib" / "CALIB_ACTIONS.json").read_text())["actions"]
        plan = json.loads((pd / "calib" / "PLAN.json").read_text())
    except (OSError, ValueError, KeyError):
        return None
    out = C.cost(actions, plan)
    ver = pd / "calib" / "CALIB_VERIFY.json"
    slots = [r for r in json.loads(ver.read_text())["records"] if r.get("event") == "slot"] if ver.is_file() else []
    end = None
    if slots:                                        # the end of the last slot (its end_ns; older records: one period on)
        last = slots[-1]
        end = last.get("end_ns", last["T_ns"] + (last["T_ns"] - slots[-2]["T_ns"] if len(slots) > 1 else 0))
    st = (status.get("steps") or {}).get("calib") or {}
    out.update(simulated_ns=end, wall_s=st.get("wall_s"), cpu_s=st.get("cpu_s"))
    return out


def cost_total(costs):
    rows = [c for c in costs.values() if c]
    keys = ("reads", "nominal_writes", "fractional_writes", "skipped_writes", "slots")
    return dict({k: sum(c["total"][k] for c in rows) for k in keys}, pairs=len(rows),
                simulated_ns=sum(c["simulated_ns"] or 0 for c in rows), wall_s=round(sum(c["wall_s"] or 0 for c in rows), 1))


# ================================================================================================ C.7: D4 (v6 A.9)

def d4_values(pair_dir, arm):
    """(sealed bound, audited value or None): the bound the arm's stage D sealed with (D/fit_d.json) and, for an audited
    arm, the largest D4 its solo scans measured (D4/fit_d.json, D4_source "this run's solo scans")."""
    def fit(rel):
        f = Path(pair_dir) / arm / rel / "fit_d.json"
        return json.loads(f.read_text()).get("cells", []) if f.is_file() else []
    sealed = {b["D4_stage"] for c in fit("D") for b in (c.get("budgets") or {}).values() if "D4_stage" in b}
    audit = [Fraction(b["D4_stage"]) for c in fit("D4") for b in (c.get("budgets") or {}).values()
             if b.get("D4_source") == "this run's solo scans"]
    return (max((Fraction(x) for x in sealed), default=None), max(audit) if audit else None)


def d4_regate(pair_dir, arm, allowance, spec, rule="one-port", eta_steps=None):
    """v6's d4_regate.regate on ARM's sealed stage D at ALLOWANCE, through eta.regate: the self-trim arm's K3 gate keeps
    its trim write's noise term (eta_K3 from the arm's D/ETA_K3.json, its trimmed cells), as sealed; byte-identical to
    v6's at eta = 0. Returns {K0: keeps margin, K3: keeps margin}."""
    import tempfile
    import eta
    pd = Path(pair_dir)
    e = checks_v7.read_json(pd / arm / "D" / "ETA_K3.json") or {}
    eta_steps = e.get("eta_k3_steps", 0) if eta_steps is None else eta_steps
    cells = e.get("trimmed_cells") or []
    with tempfile.TemporaryDirectory() as t:
        inst = Path(t) / pd.name
        inst.mkdir()
        (inst / "D").symlink_to((pd / arm / "D").resolve())
        if (pd / "inv").is_dir():
            (inst / "inv").symlink_to((pd / "inv").resolve())
        r = eta.regate(spec, inst, str(allowance), eta_steps, cells, rule)
    return dict(K0=bool(r["gate_holds_K0"]), K3=bool(r["gate_holds_K3"]))


def d4_rule(pairs, facts, spec, regate=d4_regate, rules=None):
    """C.7 with v6 A.9 (decided: the recheck covers every instance): D4* = the largest audited value over BOTH arms and
    every audited seed; if it is strictly above the sealed bound, EVERY sealed arm of every seed is regated at D4*,
    each with its own eta_K3 (the sham arm's is 0) and its plan's testError rule (RULES: {seed: rule}); an arm that
    loses its margin at a level it is judged at is flagged (premise flagged (D4)).
    Returns dict(d4_star, sealed, audited={arm: {seed: value}}, exceeds, flagged={arm: {seed: [levels]}})."""
    vals = {(s, arm): d4_values(pd, arm) for s, pd in pairs.items() for arm in ARMS}
    star = max((v[1] for v in vals.values() if v[1] is not None), default=None)
    sealed = max((v[0] for v in vals.values() if v[0] is not None), default=None)
    exceeds = bool(star is not None and sealed is not None and star > sealed)
    flagged = {arm: {} for arm in ARMS}
    if exceeds:
        for s, pd in sorted(pairs.items()):
            for arm in ARMS:
                f = facts[s][arm]
                if not (f.get("seal") and f.get("eligible")):
                    continue
                keeps = regate(pd, arm, star, spec, (rules or {}).get(s, "one-port"))
                lost = [lv for lv in ("K0", "K3") if not keeps[lv] and (lv == "K0" or f.get("room"))]
                if lost:
                    flagged[arm][str(s)] = lost
    return dict(d4_star=None if star is None else str(star), sealed=None if sealed is None else str(sealed),
                audited={arm: {str(s): str(v[1]) for (s, a), v in sorted(vals.items()) if a == arm and v[1] is not None}
                         for arm in ARMS},
                exceeds=exceeds, flagged=flagged)


# ================================================================================================ B.1: controls U and S

def controls(srcs, facts, pairs):
    """B.1, reported outside the claim: U per arm (v6 A.10: the designated seed, its run, rules_v6.u_verdict) and S
    per arm (v6 A.5: rules_v6.s_verdict over every network run record of the arm)."""
    sys.path.insert(0, str(LN))
    import rules_v6
    u = {a: dict(state="not run") for a in ARMS}
    for src in srcs:
        st = checks_v7.read_json(Path(src.top) / "U_STATUS.json")
        if not st:
            continue
        for arm, d in st.get("designations", {}).items():
            row = dict(d)
            run = st.get("runs", {}).get(arm)
            if d.get("state") == "designated":
                rec = checks_v7.read_json(Path(src.top) / f"U_{arm}_{d['seed']}" / "U" / "untrained_record.json")
                verdict, fires = rules_v6.u_verdict(rec)
                row.update(ran=run is not None and run.get("seed") == d["seed"], verdict=verdict, fires=fires)
            u[arm] = row
    s = {}
    for arm in ARMS:
        recs = []
        for seed, pd in sorted(pairs.items()):
            for n in RUNS:
                f = Path(pd) / arm / n / "noisy_record.json"
                if f.is_file():
                    recs.append((f"{seed}/{n}", json.loads(f.read_text())))
        s[arm] = rules_v6.s_verdict(recs)
    return dict(U=u, S=s)


# ================================================================================================ the analysis

def pinned_nominal(ph, repo=None):
    """P-36: the nominal words from the pinned lean_cell table (a sealed prediction with "cells", or {cell: lean_cell
    K0}), or None while P-36 is a placeholder or its file is not the pinned one (the pins check says so)."""
    import naive
    nt = ph.get("nominal_table_P36") or {}
    if not nt.get("file"):
        return None
    f = (repo or HERE.parent.parent) / nt["file"]
    if not f.is_file() or checks_v7.sha_bytes(f.read_bytes()) != nt.get("sha256"):
        return None
    doc = json.loads(f.read_text())
    return naive.nominal_words(naive.nominal_table(doc) if "cells" in doc else doc)


def inputs_from_placeholders(ph):
    """(eps, tau, p14): eps in steps (P-1), tau the tau_min used (A.5: max(P-2, k_min = 1/64)) and the P-14
    conversion, each None while a placeholder (D.2)."""
    import placeholders as PH
    import controller
    eps = PH.epsilon()
    tau = ph.get("tau_min_P2")
    p14 = ph.get("p14_P14") or {}
    p14 = None if all(v is None for v in p14.values()) else p14
    used = None if tau is None else max(Fraction(str(tau)), Fraction(controller.K_MIN).limit_denominator(64))
    return eps, used, p14                            # tau: the tau_min actually used, max(measured P-2, k_min = 1/64)


def record_mode(srcs, given=None):
    """The analysis mode: the one given, else the records' common mode, else campaign (mixed or missing modes are
    the failed 'record modes' check, and never read as test)."""
    modes = {(s.record() or {}).get("mode") for s in srcs}
    return given or (modes.pop() if len(modes) == 1 and None not in modes else "campaign")


def placeholders_at(repo, remote=None):
    """PH_AT for checks_v7.code_check: PLACEHOLDERS.json's values at a commit, from REPO or REMOTE."""
    import preflight

    def at(head):
        t = read_at(repo, head, preflight.COMPLETION_PATH, remote)
        try:
            return json.loads(t)["values"] if t else None
        except (ValueError, KeyError):
            return None
    return at


def analyse(seeds, roots, spec, draw_bytes=None, excluded_bytes=None, text=None, regen=None, ph=None, verify=None,
            mode=None, regate=d4_regate, regen_row=None, ph_at=None):
    """The analysis over ROOTS (OUTROOTs or published trees, checks_v7.sources) for every seed of SEEDS."""
    import placeholders as PH
    ph = ph if ph is not None else PH.values()
    srcs = checks_v7.sources(roots)
    given_mode = mode
    mode = record_mode(srcs, mode)
    ph_at = ph_at or placeholders_at(HERE.parent.parent)
    facts, pairs, statuses, costs, where = {}, {}, {}, {}, {}
    for src in srcs:
        rc = src.record_commit()
        for seed, pd in src.pairs().items():
            pairs[seed], statuses[seed], where[seed] = pd, src.status(pd), (src, rc)
    for s in seeds:
        pd = pairs.get(s)
        if pd is None:
            facts[s] = {a: dict(seal=False, chain_cause="no records", runs={}, checks=["no records"]) for a in ARMS}
            continue
        st = statuses[s]
        facts[s] = facts_of(pd, spec, boundary_problems(pd), st)
        src, rc = where[s]
        extra = [checks_v7.reruns_problems(pd, st), checks_v7.order_problems(st, (rc or {}).get("time"))]
        for arm in ARMS:
            for x in extra:
                facts[s][arm]["checks"] += x[arm]
            facts[s][arm]["checks"] += checks_v7.seal_problems(pd, arm, st, regen)
        costs[s] = calibration_cost(pd, st)
    rules = {}
    for src in srcs:
        rec = src.record() or {}
        rule = (rec.get("plan") or {}).get("testError_rule", "one-port")
        for r in rec.get("seeds", []):
            rules[r["seed"]] = rule
    d4 = d4_rule({s: pairs[s] for s in seeds if s in pairs}, facts, spec, regate, rules)
    for arm in ARMS:
        for s, lost in d4["flagged"][arm].items():
            facts[int(s)][arm]["d4_flagged"] = lost
    eps, tau, p14 = inputs_from_placeholders(ph)
    res = analyse_facts(facts, eps_steps=eps, tau_steps=tau, nominal_words=pinned_nominal(ph), p14=p14)
    if regen_row is None:
        regen_row = dict(ok=True, problems=[]) if regen is not None else None
    rows = checks_v7.global_checks(srcs, ph, mode, draw_bytes, excluded_bytes, text, verify, regen_row,
                                   ph_at=ph_at, given_mode=given_mode)
    lowered = checks_v7.lowers_claim(rows, mode)
    if lowered and res["primary"]["claim"] == "established":
        res["primary"]["claim"] = "not established"
    res["primary"]["lowered_by"] = lowered
    res.update(mode=mode, global_checks=rows, d4=d4, controls=controls(srcs, facts, pairs),
               calibration_cost=dict({str(s): costs.get(s) for s in seeds}, total=cost_total(costs)))
    return res


def regenerator(kernel_build, plans):
    """The seal regeneration (v6's regenerate with v7's stage D): arms.py predict on a copy of the arm's D record,
    then stage_d7 augment; byte-compared with the seal. PLANS: {pair name: the record's plan summary}."""
    import os
    import shutil
    import subprocess
    import tempfile

    def regen(pd, arm):
        pd = Path(pd)
        plan = plans.get(pd.name) or {}
        spec = LN / "specs" / "xor3.json"
        sealed = pd / arm / "seal" / f"{pd.name}.json"
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for f in ("record.json", "overlay_d.json"):
                if not (pd / arm / "D" / f).is_file():
                    return False, f"no D/{f} to regenerate from"
                shutil.copyfile(pd / arm / "D" / f, t / f)
            inv = []
            if (pd / "inv" / "inverter_gate.json").is_file():
                inv = [f"inverters={pd / 'inv' / 'inverter_gate.json'}"]
            env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
            env["LAYERED_KERNEL_BUILD"] = str(kernel_build)
            st = checks_v7.read_status(pd) or {}
            if st.get("env_sha256"):
                env["LAYERED_ENV_SHA256"] = st["env_sha256"]
            d4 = [] if plan.get("d4_bound") is None else [f"d4={plan['d4_bound']}"]
            for argv in ([sys.executable, "-B", str(HERE / "arms.py"), "predict", arm, str(pd / "calib" / "PLAN.json"),
                          str(spec), str(t), f"eta_k3={plan.get('eta_k3', 0)}", *d4,
                          f"rule={plan.get('testError_rule', 'one-port')}", *inv],
                         [sys.executable, "-B", str(LN / "stage_d7.py"), "augment", str(spec), str(t), str(t / "V5"), *inv]):
                r = subprocess.run(argv, cwd=LN, capture_output=True, text=True, env=env)
                if r.returncode:
                    return False, "regeneration failed: " + r.stderr.strip().replace(str(t), "<scratch>")[-300:]
            again = t / "V5" / "prediction.json"
            if not again.is_file() or not sealed.is_file() or again.read_bytes() != sealed.read_bytes():
                return False, "the regenerated prediction differs from the seal"
        return True, None
    return regen


def read_at(repo, commit, path, remote=None):
    """PATH's text at COMMIT, from REPO, or fetched from REMOTE when REPO lacks the commit (None when unreadable)."""
    import subprocess
    import tempfile
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=repo, capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout
    if remote is None:
        return None
    with tempfile.TemporaryDirectory() as w:
        subprocess.run(["git", "init", "-q", "--bare"], cwd=w, capture_output=True)
        f = subprocess.run(["git", "fetch", "-q", "--depth", "1", str(remote), commit], cwd=w, capture_output=True)
        if f.returncode:
            return None
        r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=w, capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None


def texts(repo, frozen_commit, text_commit, pin, remote=None):
    """(frozen, completed, pin) for C.10's text check: each file of checks_v7.TEXT_FILES at the frozen text's commit
    (the plan branch at the freeze, PLACEHOLDERS.json frozen_text_commit) and at TEXT_COMMIT (the final text, given to
    the analysis); PIN is frozen_text_sha256, the manifest's sha256."""
    if not pin or not frozen_commit:
        return ({}, {}, pin)
    frozen, completed = {}, {}
    for name in checks_v7.TEXT_FILES:
        f = read_at(repo, frozen_commit, name, remote)
        if f is not None:
            frozen[name] = f
        if text_commit:
            c = read_at(repo, text_commit, name, remote)
            if c is not None:
                completed[name] = c
    return frozen, completed, pin


def default_inputs(mode, kw):
    """The draw (published in the tree: draw_v7.draw_path) and the code's own exclusion list (excluded_v7, final),
    unless given: the same on the local and the published side."""
    import draw_v7
    import excluded_v7
    if kw.get("draw"):
        draw = Path(kw["draw"]).read_bytes()
    else:
        f = draw_v7.draw_path(mode)
        draw = f.read_bytes() if f.is_file() else None
    if kw.get("excluded"):
        excluded = Path(kw["excluded"]).read_bytes()
    else:
        try:
            excluded = draw_v7.canon(excluded_v7.build(final=True))
        except SystemExit:                                     # a blocking source unset: no final list yet
            excluded = None
    return draw, excluded


def options(rest):
    kw = dict(x.split("=", 1) for x in rest if "=" in x)
    pos = [x for x in rest if "=" not in x]
    return pos, kw


def run_cli(seeds, roots, out, kw, remote=None):
    import placeholders as PH
    ph = PH.values()
    repo = HERE.parent.parent
    mode = record_mode(checks_v7.sources(roots), kw.get("mode"))
    draw, excluded = default_inputs(mode, kw)
    if seeds is None:
        seeds = json.loads(draw)["seeds"] if draw else sorted({s for src in checks_v7.sources(roots)
                                                                for s in ((src.record() or {}).get("plan") or {}).get("seeds", [])})
    plans = {}
    for src in checks_v7.sources(roots):
        rec = src.record() or {}
        for r in rec.get("seeds", []):
            plans[r["pair"]] = rec.get("plan") or {}
    run, regen_row = checks_v7.regen_state(kw.get("kernel_build"), ph.get("lean_kernel_build_P39"))
    regen = regenerator(kw["kernel_build"], plans) if run else None
    text = texts(repo, ph.get("frozen_text_commit"), kw.get("text_commit"), ph.get("frozen_text_sha256"), remote)
    res = analyse([int(s) for s in seeds], roots, str(LN / "specs" / "xor3.json"), draw, excluded, text, regen, ph,
                  mode=kw.get("mode"), regen_row=regen_row, ph_at=placeholders_at(repo, remote))
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(res["primary"], indent=1, sort_keys=True))
    return 0


def main(argv):
    if argv[:1] == ["published"] and len(argv) >= 4:
        import tempfile
        pos, kw = options(argv[1:])
        remote, mode, out = pos
        with tempfile.TemporaryDirectory() as t:
            tree = checks_v7.fetch_published(remote, mode, t)
            return run_cli(None, [tree], out, dict(kw, mode=mode), remote)
    pos, kw = options(argv)
    if len(pos) < 3:
        print(__doc__)
        return 2
    seeds_path, *roots, out = pos
    return run_cli([int(s) for s in json.loads(Path(seeds_path).read_text())["seeds"]], roots, out, kw)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
