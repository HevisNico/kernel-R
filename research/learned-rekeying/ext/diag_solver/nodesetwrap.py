"""Diagnostic only (not a protocol tool): latchwrap.py plus one `.nodeset` line in every deck.

  nodesetwrap.py nodeset=NODE:VOLTS,NODE:VOLTS,... temp=T corner=C [log=...] -- SCRIPT [ARGS...]

The "failed: xc1_0.p" chains start with the latch output p of cell c1_0 at 1.8 V from t = 0 (latchwrap's log): the
initial operating point puts that cell in its fired state. The cell's comparator has hysteresis (its reference is
vfire while p is low, vreopen while p is high), so the operating point can have two solutions. A `.nodeset` line
only steers the operating point's iterations; if p = 0 is not a solution, the operating point still ends at p = 1.
So: with `.nodeset v(xc1_0.p)=0 ...`, a cell that then works means the failure came from which of two valid states the
operating point picked; p at 1.8 V again means the cell has only the fired state at that condition. Every deck
built by deck.build gets the line right after its last `.option` line. Deck, solver and options are otherwise
unchanged; latchwrap's logging stays on.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import condwrap  # noqa: E402
import latchwrap  # noqa: E402

NODESET = []
_orig_wrap = condwrap.wrap_deck_module


def wrap_deck_module(mod):
    _orig_wrap(mod)
    if getattr(mod, "_nodesetwrap", False):
        return
    inner = mod.build

    def build(s, cfg):
        text = inner(s, cfg)
        lines = text.split("\n")
        last = max(i for i, l in enumerate(lines) if re.match(r"^\s*\.option", l))
        line = ".nodeset " + " ".join(f"v({n})={v}" for n, v in NODESET)
        lines.insert(last + 1, line)
        condwrap._log(dict(nodeset=line))
        return "\n".join(lines)
    mod.build = build
    mod._nodesetwrap = True


condwrap.wrap_deck_module = wrap_deck_module

if __name__ == "__main__":
    argv = sys.argv[1:]
    k = argv.index("--")
    keep = []
    for a in argv[:k]:
        if a.startswith("nodeset="):
            NODESET.extend(tuple(x.split(":")) for x in a.split("=", 1)[1].split(",") if x)
        else:
            keep.append(a)
    assert NODESET, "nodeset= is required"
    sys.meta_path.insert(0, latchwrap._Finder())
    condwrap.main(keep + argv[k:])
