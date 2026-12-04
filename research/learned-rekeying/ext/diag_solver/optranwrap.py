"""Diagnostic only (not a protocol tool): fatalwrap.py plus a longer ngspice transient-op ramp.

  optranwrap.py [optran=1,1,1,100n,400u,0] temp=T corner=C [log=...] -- SCRIPT [ARGS...]

The "failed: xc1_0.p" chains: at the start of the transient every operating-point method fails (dynamic gmin, true
gmin and source stepping), and ngspice 42 falls back to its transient operating point, a pseudo-transient whose
default length is 10 us. Cell c1_0's charge node vq is tied to vr0 through rleak * cq = 40 us, so after 10 us it is
still at 0.44 V instead of 1.25 V: below the fire threshold, the cell's latch starts fired and the frozen code's
lookup of its rise fails (latchwrap's log; reproduced in batch with the session's .spiceinit and seed, see README).
Here the session sends ngspice's own `optran` command once, right before its first `tran`, with a 400 us
pseudo-transient (10 time constants). It only acts when every other operating-point method has failed; a run whose
operating point converges is unchanged. Everything else is fatalwrap.py's (a recovered "singular matrix" no longer
aborts). Each use is logged.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import condwrap  # noqa: E402
import fatalwrap  # noqa: E402

OPTRAN = ["1", "1", "1", "100n", "400u", "0"]
_orig_patch = fatalwrap.patch_session


def patch_session(mod):
    _orig_patch(mod)
    if getattr(mod, "_optranwrap", False):
        return
    inner = mod.Session.cmd

    def cmd(self, line):
        if line.startswith("tran ") and not getattr(self, "_optran_sent", False):
            self._optran_sent = True
            text = inner(self, "optran " + " ".join(OPTRAN))
            condwrap._log(dict(pid=os.getpid(), optranwrap="optran " + " ".join(OPTRAN), reply=text.strip()[-300:]))
            out = inner(self, line)
            low = out.lower()
            condwrap._log(dict(pid=os.getpid(), optranwrap="tran start", command=line,
                               transient_op_used="transient op started" in low,
                               notes=[l for l in out.splitlines() if "stepping" in l.lower() or "transient op" in l.lower()]))
            return out
        return inner(self, line)
    mod.Session.cmd = cmd
    mod._optranwrap = True


fatalwrap.patch_session = patch_session

if __name__ == "__main__":
    argv = sys.argv[1:]
    k = argv.index("--")
    keep = []
    for a in argv[:k]:
        if a.startswith("optran="):
            OPTRAN[:] = a.split("=", 1)[1].split(",")
        else:
            keep.append(a)
    assert len(OPTRAN) == 6, "optran= takes 6 values"
    sys.meta_path.insert(0, fatalwrap._Finder())
    condwrap.main(keep + argv[k:])
