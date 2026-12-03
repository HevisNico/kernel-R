"""Campaign v7: the two-arm analysis (draft Appendix C). The rules are pure functions over per-seed FACTS; `facts_of`
builds the facts of one pair from its folder with v6's code, imported unchanged (seal.load, compare_d2.observed and
differences, report_v5.ranges_of, arrival_bound.check_record); `analyse` applies the rules to every drawn seed.

  analysis_v7.py SEEDS.json OUTROOT [OUTROOT ...] OUT.json      SEEDS.json: {"seeds": [...]} (the 60 drawn seeds)

THE FACTS of one arm of one seed (dict):
  seal          True when the arm's chain (deck, inverters, calib, D, v5, seal) is done; chain_cause otherwise
  eligible      the v6 eligibility of the arm's sealed prediction (A.2: kernel K0, margin rule, bound (a))
  room          room_K3 of the sealed prediction
  trim_refused  [reasons]: the A.6 conditions met (self-trim arm only; empty for the sham arm)
  runs          {N0..N3: run facts}: step (status of the driver step: done, failed, timeout, interrupted, missing),
                interrupted_twice, record_status (the record's status), own_check (the record's own check stopped it),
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

ARMS = ("selftrim", "sham")
RUNS = ("N0", "N1", "N2", "N3")
NOISY = ("N1", "N2", "N3")
N_PAIRS = 60
ALPHA = Fraction(5, 100)
CATEGORIES = ("not eligible", "no room at K3", "trim not applicable", "stage D failed", "interrupted twice",
              "simulator failure", "timeout", "stopped by its own check", "arrival out of range", "differs",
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
    if r.get("interrupted_twice"):
        return "interrupted twice", None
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
    return None, None


def holds(f, arm):
    return category(f, arm)[0] is None


def holds_k0(f, arm):
    """K0 alone (description): eligible, the trim applicable, N0 conforms, no failed check."""
    if not (f.get("seal") and f.get("eligible")) or (arm == "selftrim" and f.get("trim_refused")) or f.get("checks"):
        return False
    return conforms_run(f.get("runs", {}).get("N0"))


def holds_k3(f, arm):
    """K3 alone (description): eligible with room, the trim applicable, N1-N3 each conform, no failed check."""
    if not (f.get("seal") and f.get("eligible") and f.get("room")) or (arm == "selftrim" and f.get("trim_refused")) \
            or f.get("checks"):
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
    if cls == 4:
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
            rows[s][arm] = dict(holds=cat is None, category=cat, detail=det,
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
    """A.6's conditions that need the sealed Lean record (decided here, Q5), on every cell trimmed by the plan (a kept
    write), from the self-trim arm's sealed K0 lean_cell, with v6's own fit.cell_valid clauses:
    - a stop above maxWrites at the centred target (clause "0 < stop <= maxWrites");
    - a both cell whose equal split breaks a single-port silent clause or the rail (clauses "silent mask (1,)",
      "silent mask (2,)", "rail port q");
    - a group whose start is within one step of its threshold (threshold - s0 < step: the precondition fails).
    Returns [reasons]; a cell not measured is left to stage D's own categories."""
    sys.path.insert(0, str(LN))
    import fit
    trimmed = {w["group"].split("/")[0] for w in plan.get("writes", [])}
    out = []
    for c in (pred or {}).get("cells", []):
        if c["cell"] not in trimmed or not c.get("measured"):
            continue
        p = lean_cell(c["lean_cell"]["K0"])
        _, clauses = fit.cell_valid(p)
        for name, slack in clauses:
            if slack > 0:
                continue
            if "stop ≤ maxWrites" in name:
                out.append(f"{c['cell']}: stop above maxWrites at the centred target ({name})")
            elif p["gate"] == "both" and (name in ("silent mask (1,)", "silent mask (2,)") or name.startswith("rail port")):
                out.append(f"{c['cell']}: the equal split breaks {name}")
        for g, m in enumerate(fit.specmod.GROUP_MASK[p["gate"]]):
            ports = [q for q in (1, 2) if m[q - 1]]
            s0 = p["help"] + sum(p["gain"][q] for q in ports)
            if fit.THETA - s0 < p["dose"] * len(ports):
                out.append(f"{c['cell']}/g{g}: start within one step of the threshold")
    return out


# ================================================================================================ from the records

def run_facts(spec, arm_dir, n, step):
    """One run's facts from ARM_DIR/N<n> and the driver's step record STEP."""
    sys.path.insert(0, str(LN))
    import analysis
    import arrival_bound
    import compare_d2
    import report_v5
    import seal as sealmod
    import spec as specmod
    st = (step or {}).get("status", "missing")
    f = dict(step=st, interrupted_twice=st == "interrupted" and bool((step or {}).get("rerun")), record_status=None,
             own_check=False, outside=[], diffs=None, lessons=[], tests={}, obs=None)
    rec_path = Path(arm_dir) / n / "noisy_record.json"
    if not rec_path.is_file():
        return f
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


def facts_of(pair_dir, spec, boundary=None):
    """{arm: facts} of one pair folder (campaign_v7.py's layout)."""
    sys.path.insert(0, str(LN))
    import seal as sealmod
    pd = Path(pair_dir)
    status = json.loads((pd / "status.json").read_text())
    steps, reruns = status.get("steps", {}), status.get("reruns", {})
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
            pred = sealmod.load(pd / arm / "seal", status["tag"], status["seed"])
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
            if step is not None:
                step = dict(step, rerun=f"{n}_{arm}" in reruns)
            f["runs"][n] = run_facts(spec, pd / arm, n, step)
        if boundary is not None:
            f["checks"] = list(boundary.get(arm, []))
        out[arm] = f
    return out


def boundary_problems(pair_dir):
    """The boundary audit (A.8) of one pair: {arm: [problems]} (a problem fails both arms' checks when it is in the
    shared calibration)."""
    import boundary_check
    pd = Path(pair_dir)
    cal = pd / "calib"
    try:
        cj = json.loads((cal / "CELLS.json").read_text())
        calib_log = json.loads((cal / "CALIB_ACTIONS.json").read_text())
        plan = json.loads((cal / "PLAN.json").read_text())
    except (OSError, ValueError) as e:
        return {a: [f"calibration records unreadable: {e}"] for a in ARMS}
    out = {}
    for arm in ARMS:
        trims = []
        for f in sorted((pd / arm).rglob("TRIM_ACTIONS.json")):
            doc = json.loads(f.read_text())
            if doc.get("arm") != arm or doc.get("plan_sha256") != plan.get("sha256"):
                out.setdefault(arm, []).append(f"{f.relative_to(pd)}: arm or plan sha256 differs")
            trims.append(doc)
        ok, bad, _ = boundary_check.check(cj["cells"], cj["a_train"], calib_log, plan, trims)
        out.setdefault(arm, []).extend(bad)
    return out


def analyse(seeds, roots, spec):
    facts, found = {}, {}
    for root in roots:
        for pd in sorted(p for p in Path(root).iterdir() if p.is_dir() and (p / "pair.json").is_file()):
            found[json.loads((pd / "pair.json").read_text())["seed"]] = pd
    for s in seeds:
        pd = found.get(s)
        if pd is None:
            facts[s] = {a: dict(seal=False, chain_cause="no records", runs={}, checks=["no records"]) for a in ARMS}
            continue
        facts[s] = facts_of(pd, spec, boundary_problems(pd))
    return analyse_facts(facts)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    seeds_path, *roots, out = argv
    seeds = [int(s) for s in json.loads(Path(seeds_path).read_text())["seeds"]]
    res = analyse(seeds, roots, str(LN / "specs" / "xor3.json"))
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(res["primary"], indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
