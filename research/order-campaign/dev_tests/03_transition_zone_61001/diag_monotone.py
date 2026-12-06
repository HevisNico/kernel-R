"""Diagnostic (not part of the campaign's procedure): does a non-monotonic zone of a noiseless bisection disappear
with tighter numerical tolerances? If so it is numerical (ngspice's time steps and tolerances), not the circuit.

  diag_monotone.py SEED joint X1 X2 ...        R's joint read (amplitude 0.49) at each vinit X
  diag_monotone.py SEED cell CELL DVF OPEN X1 X2 ...   one cell's read (port 1, amplitude 1.0, slot 0)

Each point is read twice: with the campaign deck's options (reltol 1e-4, max step 200 ns) and with tighter ones
(reltol 1e-6, max step 20 ns). The campaign deck and configuration files are not modified: the tighter options are
substituted in memory, in this process only.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # the campaign folder (ordeck, ordrive)

import ordeck
import ordrive

BASE_OPT = ".option reltol=1e-4 abstol=1e-13 vntol=1e-7 chgtol=1e-17"
TIGHT_OPT = ".option reltol=1e-6 abstol=1e-13 vntol=1e-7 chgtol=1e-17"


def tighten():
    if getattr(ordeck, "tightened", False):
        return
    ordeck.tightened = True
    build, config = ordeck.build, ordeck.config

    def build_t(*a, **k):
        t = build(*a, **k)
        assert t.count(BASE_OPT) == 1
        return t.replace(BASE_OPT, TIGHT_OPT)

    def config_t():
        c = config()
        c["circuit"]["max_step"] = "20n"
        return c
    ordeck.build, ordeck.config = build_t, config_t
    ordrive.ordeck.build, ordrive.ordeck.config = build_t, config_t


def one(mode, seed, x, tight, rest):
    if tight:
        tighten()
    tag = f"diag{seed}_{mode}_{'t' if tight else 'b'}_{x:.8f}"
    if mode == "joint":
        return ordrive.joint_read(tag, seed, x, 0.49, 0.0) is not None
    cell, dvf, opened = rest
    lat, _, _ = ordrive.calib_read(tag, seed, cell, 1, 1.0, x, dvf, 0, opened)
    return lat is not None


if __name__ == "__main__":
    seed, mode = int(sys.argv[1]), sys.argv[2]
    if mode == "joint":
        rest, xs = None, [float(v) for v in sys.argv[3:]]
    else:
        rest, xs = (sys.argv[3], float(sys.argv[4]), sys.argv[5] == "open"), [float(v) for v in sys.argv[6:]]
    with ProcessPoolExecutor(4) as pool:
        fs = {(x, t): pool.submit(one, mode, seed, x, t, rest) for t in (False, True) for x in xs}
        for t in (False, True):
            print("tight" if t else "base ", " ".join(f"{x:.7f}:{'F' if fs[(x, t)].result() else 's'}" for x in xs),
                  flush=True)
