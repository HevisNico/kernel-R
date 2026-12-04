"""Diagnostic only: condchain.py chain, every step through solverwrap.py (extra ngspice options), even at 27 C tt.

  solverchain.py SOLVER CFG.json OUT TEMP CORNER        SOLVER = comma-separated ngspice options, e.g. method=gear
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import condchain  # noqa: E402

SOLVER = None


def wrapped(argv, temp, c, preset=None, log=None):
    assert preset is None
    opts = [f"solver={SOLVER}", f"temp={temp}", f"corner={condchain.STATE['corner']}"] + ([f"log={log}"] if log else [])
    return [condchain.PY, "-B", HERE / "solverwrap.py", *opts, "--", *argv[2:]]


if __name__ == "__main__":
    SOLVER, cfgp, out, temp, corner = sys.argv[1:6]
    condchain.wrapped = wrapped
    sys.exit(condchain.main(["chain", cfgp, out, temp, corner]))
