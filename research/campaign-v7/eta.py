"""Campaign v7: the trim write's noise term in the sealed K3 budget (draft D.4), as a parameter in STEPS (as D.1
measures it). No v6 file is edited and the gate is not copied: v6's fit.read_budget (the read budget, in the guarded
integer scale) is wrapped.

  with eta.k3(eta_steps, cells, audit): ...
  eta.regate(spec, inst, allowance, eta_steps, cells)     v6's D4 regate with the same term (C.7, analysis_v7)
      inside the block, while the fit of a cell of CELLS (the trimmed cells: a kept write in the sealed plan) runs,
      every K3 read budget over ports P gains ceil(sum_{q in P} eta_mV[q] * sens[q]), where eta_mV[q] = eta_steps *
      D_mV[q] (D_mV: the port's nominal dose in mV, the record's scans.D) and sens[q] = dose / D_mV[q] (fit.py's exact
      Fractions), i.e. ceil(eta_steps * dose * |P|): the K0 allowance's form (ALLOWANCE_MV * sum(sens)) with eta_mV per
      port. K0 budgets and every other cell are unchanged; eta = 0 (the fallback of D.4), or no trimmed cell (the sham
      arm), changes nothing, byte for byte. AUDIT (a list) receives, per trimmed cell, eta in steps, the dose, D_mV and
      eta_mV per port, and every K3 term added.

fit3.rule("one-port") (stage_d3, v6) captured fit.cell_fit and fit.read_budget at its import and installs or restores
them by those references; the wrappers are installed in both places and both are restored on exit. The cell's dose is
read at its first model_score call, which in fit.cell_fit precedes every read_budget call.
"""
import contextlib
from fractions import Fraction
import math
from pathlib import Path
import sys

LN = Path(__file__).resolve().parent.parent / "layered-networks"
sys.path.insert(0, str(LN))


@contextlib.contextmanager
def k3(eta_steps, cells, audit=None):
    import fit as fitmod
    import fit3
    eta = Fraction(str(eta_steps))
    if eta < 0:
        raise ValueError(f"eta_K3 {eta_steps!r} is negative")
    cells = set(cells)
    audit = audit if audit is not None else []
    if eta == 0 or not cells:
        yield audit
        return
    saved = (fitmod.read_budget, fit3._read_budget, fitmod.cell_fit, fit3._cell_fit, fitmod.model_score)
    orig_rb, orig_cf, orig_ms = fit3._read_budget, fit3._cell_fit, fitmod.model_score
    cur = []                                                       # the cell being fitted: dict(cell, D_mV, dose, row)

    def ms(p, writes, mask):
        if cur and cur[-1]["dose"] is None:
            cur[-1]["dose"] = Fraction(p["dose"])
        return orig_ms(p, writes, mask)

    def rb(eps, sens, writes, K):
        base = orig_rb(eps, sens, writes, K)
        if K != 3 or not cur or cur[-1]["row"] is None:
            return base
        x = cur[-1]
        ports = []
        for s in sens:
            q = [q for q, d in x["D_mV"].items() if Fraction(s) == x["dose"] / d]
            if len(q) != 1:
                raise RuntimeError(f"eta_K3: sensitivity {s} matches ports {q} of {x['cell']}")
            ports.append(q[0])
        term = math.ceil(sum(eta * x["D_mV"][q] * Fraction(s) for q, s in zip(ports, sens)))
        assert term == math.ceil(eta * x["dose"] * len(ports))
        x["row"]["terms"].append(dict(ports=ports, term=term))
        return base + term

    def cf(s, rec, readout, c, layer, idx):
        row = None
        D_mV = {q: Fraction(rec["scans"]["D"][f"{c}/{q}"]) * 1000 for q in (1, 2) if f"{c}/{q}" in rec["scans"]["D"]}
        if c in cells:
            row = dict(cell=c, eta_steps=str(eta), D_mV={str(q): str(v) for q, v in D_mV.items()},
                       eta_mV={str(q): str(eta * v) for q, v in D_mV.items()}, terms=[])
        cur.append(dict(cell=c, D_mV=D_mV, dose=None, row=row))
        try:
            return orig_cf(s, rec, readout, c, layer, idx)
        finally:
            x = cur.pop()
            if row is not None:
                row["dose"] = None if x["dose"] is None else str(x["dose"])
                audit.append(row)
    fitmod.read_budget = fit3._read_budget = rb
    fitmod.cell_fit = fit3._cell_fit = cf
    fitmod.model_score = ms
    try:
        yield audit
    finally:
        (fitmod.read_budget, fit3._read_budget, fitmod.cell_fit, fit3._cell_fit, fitmod.model_score) = saved


def trimmed_cells(plan):
    """The cells with a kept write in the sealed plan."""
    return sorted({w["group"].split("/")[0] for w in plan["writes"]})


def regate(spec, inst, allowance, eta_steps, cells, rule="one-port", audit=None):
    """v6's d4_regate.regate (C.7's recheck at the audited D4) with the trim write's noise term of the arm's sealed K3
    budget: inside k3(ETA_STEPS, CELLS), so the K3 gate it recomputes is the one the arm sealed with. CELLS: the
    trimmed cells (the self-trim arm), [] for the sham arm. With eta = 0 or no cell it is v6's regate, byte for byte.
    AUDIT (a list) receives k3's rows: every K3 term added during the regate's refits."""
    import d4_regate
    with k3(eta_steps, cells, audit):
        return d4_regate.regate(spec, inst, allowance, rule)
