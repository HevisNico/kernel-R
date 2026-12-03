"""Campaign v7: the naive predictors (draft C.5) and the proof-budget report (draft D.2). Pure functions; descriptive,
no verdict.

C.5. Each predictor gives, for a run, the training words {layer/cell/group: word} and the test cell bits
{pattern: {cell: bool}}; it is scored against the run's observation (compare_d2.observed) per letter (every letter of
every training word, and every cell read of every test pattern as a letter F / s) and per cell bit, for each arm and
level (K0: N0; K3: N1-N3), on the completed runs:
  1. nominal writes: each cell's word from the nominal dose and threshold, ignoring mismatch and trim (NOMINAL_WORDS,
     given by the draft's nominal model: an input until then);
  2. always F: every letter F, every cell bit 1;
  3. the untrimmed seal: the sham arm's sealed prediction, scored on the self-trim arm's runs.

D.2. For every read group of every cell, in both arms, from the sealed K0 Lean record (E: trainError, testError; the
step D: dose, or 2 dose for a both group) and the measured eps and tau (in steps, converted to the guarded scale by one
step = D, P-14): at the target T = (D - tau)/2,
  guarded:  trainError + eps < T  and  T + eps + (tau - 1) + max(trainError, testError) <= D;
  both (one group write):  T + eps + (tau - 1) + 1 + max(trainError, testError) <= D;
  native:   eps_ln + tau_ln / 2 < d_ln / 2 - E_ln - 1/8000, only when the ln-unit values are given (P-14).
Reported, not a gate.
"""
from fractions import Fraction as F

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

def budget_rows(cells, eps_steps, tau_steps, native=None):
    """CELLS: the sealed prediction's cells (lean_cell K0). EPS_STEPS, TAU_STEPS: Fractions or decimal strings (steps).
    NATIVE: optional {cell/g: dict(eps_ln, tau_ln, d_ln, E_ln)}. One row per read group."""
    eps_s, tau_s = F(str(eps_steps)), F(str(tau_steps))
    rows = []
    for c in cells:
        if not c.get("measured"):
            rows.append(dict(cell=c["cell"], measured=False))
            continue
        lc = c["lean_cell"]["K0"]
        for g, ports in enumerate(GROUP_PORTS[lc["gate"]]):
            D = F(lc["dose"]) * len(ports)
            eps, tau = eps_s * D, tau_s * D
            T = (D - tau) / 2
            tr, te = F(lc["trainError"]), F(lc["testError"])
            row = dict(cell=c["cell"], group=g, gate=lc["gate"], D=str(D), eps=str(eps), tau=str(tau), T=str(T),
                       guarded=bool(tr + eps < T and T + eps + (tau - 1) + max(tr, te) <= D))
            if lc["gate"] == "both":
                row["both_group_write"] = bool(T + eps + (tau - 1) + 1 + max(tr, te) <= D)
            nv = (native or {}).get(f"{c['cell']}/g{g}")
            if nv:
                e, t, d, E = (F(str(nv[k])) for k in ("eps_ln", "tau_ln", "d_ln", "E_ln"))
                row["native"] = bool(e + t / 2 < d / 2 - E - F(1, 8000))
            else:
                row["native"] = "not computed (ln units, P-14)"
            rows.append(row)
    return rows
