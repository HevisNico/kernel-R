"""Supplementary run with the corrected start (declared apart, see PLAN_EXT.md): condchain.py chain, every step
through diag_solver/optranwrap.py. Development only, not preregistered.

  fixchain.py CFG.json OUT TEMP CORNER

optranwrap.py changes two things in the frozen session, and only when the simulator's starting point needs them:
- a "singular matrix" warning printed while ngspice still found its starting point ("True gmin stepping completed",
  "Initial Transient Solution", ...) no longer aborts the run;
- ngspice's transient-op fallback, used only when every other operating-point method fails, runs for 400 us instead of
  its default 10 us (vq's time constant is 40 us), through ngspice's own `optran` command.
A run whose starting point converges is unchanged. Each use is logged in the step's WRAP_LOG.jsonl.
Unlike condchain.py, every step is wrapped, at 27 °C, tt as well.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import condchain  # noqa: E402

WRAP = HERE / "diag_solver" / "optranwrap.py"


def wrapped(argv, temp, c, preset=None, log=None):
    assert preset is None, "fixchain runs no preset"
    opts = [f"temp={temp}", f"corner={condchain.STATE['corner']}"] + ([f"log={log}"] if log else [])
    return [condchain.PY, "-B", WRAP, *opts, "--", *argv[2:]]


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    cfgp, out, temp, corner = sys.argv[1:5]
    condchain.wrapped = wrapped
    sys.exit(condchain.main(["chain", cfgp, out, temp, corner]))
