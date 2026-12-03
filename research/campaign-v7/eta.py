"""Campaign v7: the trim write's noise term in the sealed K3 budget (draft D.4), as a parameter. No v6 file is edited
and the gate is not copied: v6's fit.read_budget (the K0 / K3 read budget, in the guarded integer scale) is wrapped.

  with eta.k3(eta_mV, cells): ...   inside the block, while the fit of a cell of CELLS (the trimmed cells: a kept write
                                    in the sealed plan) runs, every K3 read budget gains ceil(eta_mV * sum(sens)), sens
                                    the ports' sensitivities (score units per mV), as v6's K0 allowance ALLOWANCE_MV
                                    enters the K0 budget. K0 budgets and every other cell are unchanged. eta_mV = 0 (the
                                    fallback of D.4), or no trimmed cell (the sham arm), changes nothing, byte for byte.

fit3.rule("one-port") (stage_d3, v6) captured fit.cell_fit and fit.read_budget at its import and installs or restores
them by those references; the wrappers are therefore installed in both places (fit.* and fit3._*) and both are
restored on exit.
"""
import contextlib
from fractions import Fraction
import math
from pathlib import Path
import sys

LN = Path(__file__).resolve().parent.parent / "layered-networks"
sys.path.insert(0, str(LN))


@contextlib.contextmanager
def k3(eta_mV, cells):
    import fit as fitmod
    import fit3
    eta = Fraction(str(eta_mV))
    if eta < 0:
        raise ValueError(f"eta_K3 {eta_mV!r} is negative")
    cells = set(cells)
    if eta == 0 or not cells:
        yield
        return
    saved = (fitmod.read_budget, fit3._read_budget, fitmod.cell_fit, fit3._cell_fit)
    orig_rb, orig_cf = fit3._read_budget, fit3._cell_fit
    current = []

    def rb(eps, sens, writes, K):
        base = orig_rb(eps, sens, writes, K)
        if K == 3 and current and current[-1] in cells:
            return base + math.ceil(eta * sum(Fraction(s) for s in sens))
        return base

    def cf(s, rec, readout, c, layer, idx):
        current.append(c)
        try:
            return orig_cf(s, rec, readout, c, layer, idx)
        finally:
            current.pop()
    fitmod.read_budget = fit3._read_budget = rb
    fitmod.cell_fit = fit3._cell_fit = cf
    try:
        yield
    finally:
        fitmod.read_budget, fit3._read_budget, fitmod.cell_fit, fit3._cell_fit = saved


def trimmed_cells(plan):
    """The cells with a kept write in the sealed plan."""
    return sorted({w["group"].split("/")[0] for w in plan["writes"]})
