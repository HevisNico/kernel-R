"""Diagnostic only: condchain.py chain, every step through fatalwrap.py (recovered "singular matrix" no longer aborts).

  fatalchain.py CFG.json OUT TEMP CORNER
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import condchain  # noqa: E402


def wrapped(argv, temp, c, preset=None, log=None):
    assert preset is None
    opts = [f"temp={temp}", f"corner={condchain.STATE['corner']}"] + ([f"log={log}"] if log else [])
    return [condchain.PY, "-B", HERE / "fatalwrap.py", *opts, "--", *argv[2:]]


if __name__ == "__main__":
    cfgp, out, temp, corner = sys.argv[1:5]
    condchain.wrapped = wrapped
    sys.exit(condchain.main(["chain", cfgp, out, temp, corner]))
