"""Diagnostic only (not a protocol tool): condwrap.py plus extra ngspice options.

  solverwrap.py solver=OPT1,OPT2,... temp=T corner=C [log=...] -- SCRIPT [ARGS...]

Every deck built by deck.build gets, besides condwrap's temperature and corner, one extra line
`.option OPT1 OPT2 ...` inserted right after its last `.option` line, so that it overrides the deck's own settings
(ngspice reads options in order). Used to ask whether the phase-2 step-D failures are numerical.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import condwrap  # noqa: E402

EXTRA = []
_orig_wrap = condwrap.wrap_deck_module


def wrap_deck_module(mod):
    _orig_wrap(mod)
    if getattr(mod, "_solverwrap", False):
        return
    inner = mod.build

    def build(s, cfg):
        text = inner(s, cfg)
        lines = text.split("\n")
        last = max(i for i, l in enumerate(lines) if re.match(r"^\s*\.option", l))
        lines.insert(last + 1, ".option " + " ".join(EXTRA))
        out = "\n".join(lines)
        condwrap._log(dict(solver_extra=" ".join(EXTRA)))
        return out
    mod.build = build
    mod._solverwrap = True


condwrap.wrap_deck_module = wrap_deck_module

if __name__ == "__main__":
    argv = sys.argv[1:]
    k = argv.index("--")
    keep = []
    for a in argv[:k]:
        if a.startswith("solver="):
            EXTRA.extend(x for x in a.split("=", 1)[1].split(",") if x)
        else:
            keep.append(a)
    assert EXTRA, "solver= is required"
    condwrap.main(keep + argv[k:])
