"""Diagnostic only (not a protocol tool): condwrap.py, with the frozen session's latch-rise lookup logged.

  latchwrap.py temp=T corner=C [log=...] -- SCRIPT [ARGS...]

Four phase-2 chains stopped in stage D with "failed: xc1_0.p": stage_d.py's drive() stops the transient when a
watched latch node goes above 0.9 V, then asks for the date of its rise through 0.9 V after (pulse date - 1000 ns)
and asserts that one exists. The assertion fails when no such rise is found. Here session.Session.rise is wrapped:
when it finds no rise, the node's state is logged to log= (value at the first and last time points, at `after`, its
minimum and maximum before and after `after`, the date of its first crossing of 0.9 V in either direction). Nothing
else changes: the lookup still returns None and the frozen code still fails as it did.
"""
import importlib.abc
import importlib.machinery
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import condwrap  # noqa: E402


def _num(text):
    try:
        return float(text.strip().split("=")[-1].split()[0])
    except (ValueError, IndexError):
        return text.strip()[-200:]


def patch_session(mod):
    if getattr(mod, "_latchwrap", False):
        return
    orig = mod.Session.rise

    def rise(self, node, after, k=1):
        got = orig(self, node, after, k)
        if got is None:
            v = f"v({node})"
            info = dict(pid=os.getpid(), latchwrap="no rise", node=node, after_s=after, k=k, now_s=self.now)
            info["v_first"] = _num(self.cmd(f"print {v}[0]"))
            info["v_last"] = _num(self.cmd(f"print {v}[length(time)-1]"))
            info["t_first"] = _num(self.cmd("print time[0]"))
            for tag, q in (("v_at_after", f"find {v} at={after:.12g}"),
                           ("max_before", f"max {v} from=0 to={max(after, 0):.12g}"),
                           ("min_before", f"min {v} from=0 to={max(after, 0):.12g}"),
                           ("max_after", f"max {v} from={max(after, 0):.12g}"),
                           ("min_after", f"min {v} from={max(after, 0):.12g}"),
                           ("first_cross_0p9", f"when {v}=0.9 cross=1"),
                           ("first_rise_0p9", f"when {v}=0.9 rise=1"),
                           ("first_fall_0p9", f"when {v}=0.9 fall=1")):
                self.n += 1
                name = f"lw{self.n}"
                out = self.cmd(f"meas tran {name} {q}")
                info[tag] = None if "failed" in out.lower() or "out of interval" in out.lower() else \
                    _num(self.cmd(f"print {name}"))
            condwrap._log(info)
        return got
    mod.Session.rise = rise
    mod._latchwrap = True


class _Loader(importlib.abc.Loader):
    def __init__(self, inner):
        self.inner = inner

    def create_module(self, spec):
        return self.inner.create_module(spec)

    def exec_module(self, module):
        self.inner.exec_module(module)
        if Path(module.__file__).resolve().parent.name == "layered-networks":
            patch_session(module)


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name != "session":
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is not None and spec.loader is not None:
            spec.loader = _Loader(spec.loader)
        return spec


if __name__ == "__main__":
    sys.meta_path.insert(0, _Finder())
    condwrap.main(sys.argv[1:])
