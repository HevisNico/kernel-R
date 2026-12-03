"""Campaign v7: the two-arm analysis. The statistics are pure functions (no I/O); `analyse` builds their inputs from a
finished OUTROOT of campaign_v7.py and the v6 comparison code, imported unchanged.

  analysis_v7.py OUTROOT [OUTROOT ...] SPEC OUT.json

PER PAIR (one seed, one mismatch, one noise draw; arms SELFTRIM and SHAM), per arm, four runs: N0 (noiseless) and
N1-N3 (noisy, the K0 commands replayed). Each run is compared with the ARM's own K0 seal (stage D of the arm's network)
by compare_d2 (v6), and summarised as in rules_v6: status finished / stopped_by_check / not completed, out_of_range,
comparison held / refuted.

HELD (an arm, a pair): HELD_RULE. Until the draft fixes it, "all4": the four runs finished, in range, and held.
  "not held": any run refuted (or stopped by its own check in range);
  "not counted": otherwise (a run not completed, or a premise violated: an arrival out of its sealed range).
PRIMARY: the four-cell table over the pairs counted in both arms (held / not held x held / not held); the count of
  pairs held in each arm out of N_PAIRS (60/60); McNemar's exact one-sided test on the discordant pairs:
  b = held in SELFTRIM only, c = held in SHAM only, p = P(X >= b), X ~ Binomial(b + c, 1/2).
SECONDARY: conformity to the K0 seal over the four runs, both arms: per run (N0..N3) and in all four, the number of
  pairs whose run held, per arm.
CONTROLLER BOUNDARY: boundary_check.check on every pair's logs (calibration, and the trim session of every run of both
  arms); a pair that fails it is reported and its SELFTRIM arm is "not counted".
"""
from fractions import Fraction
import json
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(HERE))

ARMS = ("selftrim", "sham")
RUNS = ("N0", "N1", "N2", "N3")
N_PAIRS = 60
HELD_RULE = "all4"
HELD, NOT_HELD, NOT_COUNTED = "held", "not held", "not counted"


# ================================================================================================ pure rules

def run_word(r):
    """A run summary (rules_v6's form) -> held / not held / not counted."""
    r = r or {}
    if r.get("out_of_range"):
        return NOT_COUNTED
    if r.get("status") == "stopped_by_check":
        return NOT_HELD
    if r.get("status") == "finished" and r.get("comparison") in ("held", "refuted"):
        return HELD if r["comparison"] == "held" else NOT_HELD
    return NOT_COUNTED


def arm_word(runs, rule=HELD_RULE):
    """RUNS: {N0..N3: run summary}. The arm's word under RULE."""
    if rule != "all4":
        raise ValueError(f"unknown held rule {rule!r}")
    words = [run_word((runs or {}).get(n)) for n in RUNS]
    if NOT_HELD in words:
        return NOT_HELD
    if all(w == HELD for w in words):
        return HELD
    return NOT_COUNTED


def table(pairs):
    """PAIRS: [(selftrim word, sham word)]. The four cells over the pairs counted in both arms."""
    t = {f"selftrim {a} / sham {b}": 0 for a in (HELD, NOT_HELD) for b in (HELD, NOT_HELD)}
    excluded = 0
    for a, b in pairs:
        if NOT_COUNTED in (a, b):
            excluded += 1
            continue
        t[f"selftrim {a} / sham {b}"] += 1
    return t, excluded


def mcnemar_one_sided(b, c):
    """Exact one-sided McNemar: P(X >= b), X ~ Binomial(b + c, 1/2), as an exact Fraction (1 when b + c = 0)."""
    n = b + c
    if n == 0:
        return Fraction(1)
    return Fraction(sum(comb(n, i) for i in range(b, n + 1)), 2 ** n)


def primary(pairs, n_pairs=N_PAIRS):
    t, excluded = table(pairs)
    b = t[f"selftrim {HELD} / sham {NOT_HELD}"]
    c = t[f"selftrim {NOT_HELD} / sham {HELD}"]
    p = mcnemar_one_sided(b, c)
    return dict(table=t, pairs=len(pairs), n_pairs=n_pairs, not_counted_in_an_arm=excluded,
                held=dict(selftrim=sum(1 for a, _ in pairs if a == HELD), sham=sum(1 for _, x in pairs if x == HELD)),
                discordant=dict(b_selftrim_only=b, c_sham_only=c),
                mcnemar_one_sided=dict(p=str(p), p_float=float(p)))


def secondary(per_pair):
    """PER_PAIR: [{arm: {run: summary}}]. Conformity to the K0 seal, per arm, per run and in all four."""
    out = {}
    for arm in ARMS:
        per_run = {n: sum(1 for x in per_pair if run_word(x.get(arm, {}).get(n)) == HELD) for n in RUNS}
        all4 = sum(1 for x in per_pair if all(run_word(x.get(arm, {}).get(n)) == HELD for n in RUNS))
        out[arm] = dict(per_run=per_run, all_four=all4, pairs=len(per_pair))
    return out


# ================================================================================================ from the records

def run_summary(spec_path, arm_dir, run):
    """compare_d2's comparison of ARM_DIR/RUN against ARM_DIR's own seal, in rules_v6's form."""
    sys.path.insert(0, str(LN))
    import analysis
    import arrival_bound
    import compare_d2
    import report_v5
    import seal as sealmod
    rec_path = Path(arm_dir) / run / "noisy_record.json"
    if not rec_path.is_file():
        return dict(status="not completed", out_of_range=None, comparison=None, why="no record")
    rec = json.loads(rec_path.read_text())
    st = rec.get("status")
    status = "finished" if st == "done" else ("stopped_by_check" if analysis.own_check(st) else "not completed")
    pred = sealmod.load(Path(arm_dir) / "seal", rec["tag"], rec["seed"])
    rg = report_v5.ranges_of(pred)
    oor = arrival_bound.check_record(rec, rg)["premise_violated"] if rg is not None else None
    comp = None
    if status == "finished":
        v = compare_d2.compare(Path(arm_dir) / "seal", spec_path, rec_path, "auto")["verdict"]
        comp = {"agrees": "held", "refuted": "refuted"}.get(v)
    return dict(status=status, out_of_range=oor, comparison=comp)


def boundary(pair_dir, arm_dirs):
    import boundary_check
    cal = Path(pair_dir) / "calib"
    cj = json.loads((cal / "CELLS.json").read_text())
    trims = []
    for arm, d in arm_dirs.items():
        for f in sorted(Path(d).rglob("TRIM_ACTIONS.json")):
            doc = json.loads(f.read_text())
            if doc.get("arm") != arm:
                return False, [f"{f}: arm {doc.get('arm')!r}, not {arm}"]
            trims.append(doc)
    ok, bad, _ = boundary_check.check(cj["cells"], cj["a_train"], json.loads((cal / "CALIB_ACTIONS.json").read_text()),
                                      json.loads((cal / "PLAN.json").read_text()), trims)
    return ok, bad


def analyse(roots, spec_path):
    pairs, per_pair, rows, bnd = [], [], [], {}
    for root in roots:
        for pd in sorted(p for p in Path(root).iterdir() if p.is_dir() and (p / "pair.json").is_file()):
            arm_dirs = {a: pd / a for a in ARMS}
            runs = {a: {n: run_summary(spec_path, arm_dirs[a], n) for n in RUNS} for a in ARMS}
            words = {a: arm_word(runs[a]) for a in ARMS}
            try:
                ok, bad = boundary(pd, arm_dirs)
            except (OSError, ValueError, KeyError) as e:
                ok, bad = False, [f"boundary check could not run: {e}"]
            bnd[pd.name] = dict(ok=ok, problems=bad)
            if not ok:
                words["selftrim"] = NOT_COUNTED
            pairs.append((words["selftrim"], words["sham"]))
            per_pair.append(runs)
            rows.append(dict(pair=pd.name, words=words, runs=runs, boundary_ok=ok))
    return dict(format="campaign-v7-analysis/1", held_rule=HELD_RULE, primary=primary(pairs), secondary=secondary(per_pair),
                boundary=bnd, pairs=rows)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    *roots, spec_path, out = argv
    res = analyse(roots, spec_path)
    Path(out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps(res["primary"], indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
