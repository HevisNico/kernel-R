"""Campaign v7: the naive predictors (draft C.5) and the proof-budget report (draft D.2). Pure functions; descriptive,
no verdict.

C.5. Each predictor gives, for a run, the training words {layer/cell/group: word} and the test cell bits
{pattern: {cell: bool}}; it is scored against the run's observation (compare_d2.observed) per letter (every letter of
every training word, and every cell read of every test pattern as a letter F / s) and per cell bit, for each arm and
level (K0: N0; K3: N1-N3), on the completed runs:
  1. nominal writes: each cell's word from the nominal table (P-36: the fitted lean_cell table of one stage D on the
     zero-mismatch instance, run in the rehearsal, a pinned file), with the same lean_cell machinery: word = "s" x stop
     + "F" x hold per group (nominal_table, nominal_words);
  2. always F: every letter F, every cell bit 1;
  3. the untrimmed seal: the sham arm's sealed prediction, scored on the self-trim arm's runs.

D.2. For every read group of every cell, in both arms, from the sealed K0 Lean record (E: trainError, testError; the
step D: dose, or 2 dose for a both group) and the measured eps and tau (in steps, converted to the guarded scale by
P-14's score_per_step: "dose", one step = D, or a number): at the target T = (D - tau)/2,
  guarded:  trainError + eps < T  and  T + eps + (tau - 1) + max(trainError, testError) <= D;
  both (one group write):  T + eps + (tau - 1) + 1 + max(trainError, testError) <= D;
  native:   eps_ln + tau_ln / 2 < d_ln / 2 - E_ln - 1/8000, with d = the port's nominal dose of the sealed Lean record
            and E = the cell's sealed K3 bound max(trainError, testError), both converted to ln units by P-14's
            ln_per_score, eps_ln = eps_steps d_ln, tau_ln = tau_steps d_ln; computed only when P14 is
            given; one step in ln units is d_ln, or P-14's score_per_step times ln_per_score when it is a number.
            Beside it, not in the condition: the calibration's measured local dose ln(X_{n-1} / X_n) per group
            (A.3), d in ln units directly, with any difference beyond eps listed.
Reported, not a gate.
"""
from fractions import Fraction as F
import math

GROUP_PORTS = dict(copy=[(1,)], either=[(1,), (2,)], both=[(1, 2)])


# ================================================================================================ C.5

def letters(words, cells):
    """[(kind, key, value)]: one letter per training-word position and per test cell read."""
    out = [("word", f"{k}/{j}", w[j]) for k, w in sorted(words.items()) for j in range(len(w))]
    out += [("test", f"{p}/{c}", "F" if b else "s") for p, bits in sorted(cells.items()) for c, b in sorted(bits.items())]
    return out


def score(pred, obs):
    """(letters right, letters, cell bits right, cell bits) of PRED against OBS; a missing letter counts wrong."""
    want = {(k, key): v for k, key, v in letters(obs["words"], obs["cells"])}
    have = {(k, key): v for k, key, v in letters(pred.get("words", {}), pred.get("cells", {}))}
    lr = sum(1 for x, v in want.items() if have.get(x) == v)
    bits = [(p, c, b) for p, bb in obs["cells"].items() for c, b in bb.items()]
    br = sum(1 for p, c, b in bits if pred.get("cells", {}).get(p, {}).get(c) == b)
    return lr, len(want), br, len(bits)


def nominal_table(pred):
    """P-36: {cell: lean_cell K0} from the sealed prediction of the zero-mismatch stage D."""
    return {c["cell"]: c["lean_cell"]["K0"] for c in pred["cells"] if c.get("measured")}


def nominal_words(table, hold=2):
    """{layer/cell/group: word}: the model's word of each group (need letters s, then HOLD letters F), from TABLE."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "layered-networks"))
    import fit
    out = {}
    for cell, lc in sorted(table.items()):
        p = dict(lc, gain={int(k): int(v) for k, v in lc["gain"].items()})
        k, i = cell[1:].split("_")
        for g in range(len(GROUP_PORTS[p["gate"]])):
            out[f"{k}/{i}/{g}"] = "s" * fit.stop(p, g) + "F" * hold
    return out


def always_f(obs):
    return dict(words={k: "F" * len(w) for k, w in obs["words"].items()},
                cells={p: {c: True for c in bb} for p, bb in obs["cells"].items()})


def tally(rows):
    lr, ln, br, bn = (sum(r[i] for r in rows) for i in range(4))
    return dict(runs=len(rows), letters_right=lr, letters=ln, letter_accuracy=lr / ln if ln else None,
                cell_bits_right=br, cell_bits=bn, cell_bit_accuracy=br / bn if bn else None)


def naive_table(runs, nominal_words=None):
    """RUNS: [dict(seed, arm, run, obs, sham_seal)] (completed runs; sham_seal: the sham arm's sealed prediction of the
    seed, or None). Returns {predictor: {arm: {level: tally}}}."""
    out = {"nominal writes": {}, "always F": {}, "untrimmed seal": {}}
    for arm in ("selftrim", "sham"):
        for level, names in (("K0", ("N0",)), ("K3", ("N1", "N2", "N3"))):
            sel = [r for r in runs if r["arm"] == arm and r["run"] in names]
            out["always F"].setdefault(arm, {})[level] = tally([score(always_f(r["obs"]), r["obs"]) for r in sel])
            if nominal_words is not None:
                out["nominal writes"].setdefault(arm, {})[level] = tally(
                    [score(dict(words=nominal_words, cells={}), r["obs"]) for r in sel])
            if arm == "selftrim":
                out["untrimmed seal"].setdefault(arm, {})[level] = tally(
                    [score(r["sham_seal"], r["obs"]) for r in sel if r.get("sham_seal")])
    if nominal_words is None:
        out["nominal writes"] = "not computed: the nominal model is not given yet"
    return out


# ================================================================================================ D.2

def p14_parts(p14):
    """P-14 as (score_per_step, ln_per_score): SCORE_PER_STEP is "dose" (one step = the read group's nominal dose D of
    the sealed record) or a number of score units; LN_PER_SCORE the ln units of one score unit (None: native not
    computed). A bare number is LN_PER_SCORE with one step = D."""
    if p14 is None:
        return None, None
    if isinstance(p14, dict):
        return p14.get("score_per_step"), p14.get("ln_per_score")
    return "dose", p14


def budget_rows(cells, eps_steps, tau_steps, p14=None, measured_ln=None):
    """CELLS: the sealed prediction's cells (lean_cell K0 and K3). EPS_STEPS, TAU_STEPS: Fractions or decimal strings
    (steps). P14: the unit conversion (p14_parts): steps to the guarded score scale, and score units to ln units; the
    guarded and both forms need the first, the native form the second (each "not computed (P-14)" without it).
    MEASURED_LN: {cell/g: ln(X_{n-1}/X_n)} from the calibration (the cross-check). One row per read group."""
    eps_s, tau_s = F(str(eps_steps)), F(str(tau_steps))
    per_step, ln_per = p14_parts(p14)
    rows = []
    for c in cells:
        if not c.get("measured"):
            rows.append(dict(cell=c["cell"], measured=False))
            continue
        lc = c["lean_cell"]["K0"]
        for g, ports in enumerate(GROUP_PORTS[lc["gate"]]):
            D = F(lc["dose"]) * len(ports)
            tr, te = F(lc["trainError"]), F(lc["testError"])
            row = dict(cell=c["cell"], group=g, gate=lc["gate"], D=str(D))
            if per_step is None:
                row["guarded"] = "not computed (steps to score units, P-14)"
            else:
                unit = D if per_step == "dose" else F(str(per_step)) * len(ports)
                eps, tau = eps_s * unit, tau_s * unit
                T = (D - tau) / 2
                row.update(eps=str(eps), tau=str(tau), T=str(T),
                           guarded=bool(tr + eps < T and T + eps + (tau - 1) + max(tr, te) <= D))
                if lc["gate"] == "both":
                    row["both_group_write"] = bool(T + eps + (tau - 1) + 1 + max(tr, te) <= D)
            k3 = c["lean_cell"]["K3"]
            if ln_per is not None:
                f = F(str(ln_per))
                d_ln, E_ln = F(lc["dose"]) * f, max(F(k3["trainError"]), F(k3["testError"])) * f
                step_ln = d_ln if per_step in (None, "dose") else F(str(per_step)) * f     # one step, in ln units
                e_ln, t_ln = eps_s * step_ln, tau_s * step_ln
                row.update(d_ln=str(d_ln), E_ln=str(E_ln), native=bool(e_ln + t_ln / 2 < d_ln / 2 - E_ln - F(1, 8000)))
                m = (measured_ln or {}).get(f"{c['cell']}/g{g}")
                if m is not None:
                    row["measured_d_ln"] = m
                    row["measured_differs_beyond_eps"] = bool(abs(F(str(m)) - d_ln) > e_ln)
            else:
                row["native"] = "not computed (ln units, P-14)"
            rows.append(row)
    return rows
