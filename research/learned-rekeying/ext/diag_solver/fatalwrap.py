"""Diagnostic only (not a protocol tool): condwrap.py, with one change to the frozen session's abort rule.

  fatalwrap.py temp=T corner=C [log=...] -- SCRIPT [ARGS...]

The frozen session (layered-networks/session.py) aborts a run when a command's output contains any of FATAL, which
includes "singular matrix". ngspice prints "Warning: singular matrix" during the initial operating point's dynamic gmin
stepping and then often recovers ("True gmin stepping completed", "Initial Transient Solution"). Here only that case
no longer aborts. A "singular matrix" without one of those recovery notices in the same output still aborts, as do
the other FATAL messages. Deck, solver and options are unchanged. Every occurrence is appended to log= with the
command and whether the recovery notices were present.
"""
import importlib.abc
import importlib.machinery
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import condwrap  # noqa: E402

RECOVERED = ("true gmin stepping completed", "source stepping completed", "initial transient solution")


def patch_session(mod):
    if getattr(mod, "_fatalwrap", False):
        return
    full = tuple(mod.FATAL)
    mod.FATAL = tuple(t for t in full if t != "singular matrix")
    orig = mod.Session.cmd

    def cmd(self, line):
        text = orig(self, line)                       # aborts on every FATAL but "singular matrix"
        low = text.lower()
        if "singular matrix" in low:
            rec = any(t in low for t in RECOVERED)
            condwrap._log(dict(pid=os.getpid(), fatalwrap="singular matrix", command=line, recovered=rec))
            if not rec:
                raise RuntimeError("fatal simulator message during: " + line + "\n" + text[-2000:])
        return text
    mod.Session.cmd = cmd
    mod._fatalwrap = True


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
