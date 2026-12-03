"""Run one kernel-R script with the simulator temperature and/or the process corner overridden.
Development only, not preregistered. Method of research/temperature-study/krwrap.py (own code, extended to the
corner): the script is run unchanged (runpy); nothing in a code tree is modified.

  condwrap.py [temp=T] [corner=C] [log=WRAP_LOG.jsonl] -- SCRIPT [ARGS...]

Every layered-network deck is built by `deck.build(s, cfg)` of the layered-networks folder the script imports. An
import hook wraps that one function, in this process only. build() receives a deep copy of cfg with
- temp=T:   cfg["circuit"]["temperature"] = T, so the deck's single `.option temp=` line carries T;
- corner=C: cfg["circuit"]["section"] = "<C>_mm" (C in tt, ss, ff, sf, fs), so the deck's single
            `.lib "pdk/models/sky130.lib.spice" <C>_mm` line selects the corner, mismatch kept.
Nothing else in cfg changes. The SKY130 `_mm` sections differ only by the corner file they include; the mismatch
draw (`setseed S`, then `reset`) is the same in the five corners (ext/cornercheck.py: vth0 deltas additive, toxe
deltas proportional to the corner value, equal to the printed precision).
The inverter gate (indeck_noise4.py -> invinst.indeck) measures a copy of the deck file with only its drive sources
changed, so it inherits both lines from the deck; check_decks (ext/condchain.py) verifies them on the files.
One JSON line per wrapped build() is appended to log=.
Without temp= and corner= the hook is not installed and the script runs exactly as it is.
"""
import copy
import hashlib
import importlib.abc
import importlib.machinery
import json
import os
from pathlib import Path
import re
import runpy
import sys

CORNERS = ("tt", "ss", "ff", "sf", "fs")
STATE = dict(temp=None, corner=None, log=None)


def _log(rec):
    if STATE["log"]:
        with open(STATE["log"], "a") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")


def wrap_deck_module(mod):
    if getattr(mod, "_condwrap", False):
        return
    orig = mod.build
    path = Path(mod.__file__).resolve()
    dsha = hashlib.sha256(path.read_bytes()).hexdigest()

    def build(s, cfg):
        c2 = copy.deepcopy(cfg)
        if STATE["temp"] is not None:
            c2["circuit"]["temperature"] = STATE["temp"]
        if STATE["corner"] is not None:
            c2["circuit"]["section"] = f"{STATE['corner']}_mm"
        text = orig(s, c2)
        _log(dict(pid=os.getpid(), deck_py=str(path), deck_py_sha256=dsha,
                  temp_lines=re.findall(r"(?m)^\.option temp=(\S+)$", text),
                  lib_lines=re.findall(r'(?m)^\.lib "pdk/models/sky130\.lib\.spice" (\S+)$', text),
                  temp_requested=STATE["temp"], corner_requested=STATE["corner"]))
        return text
    mod.build = build
    mod._condwrap = True


class _Loader(importlib.abc.Loader):
    def __init__(self, inner):
        self.inner = inner

    def create_module(self, spec):
        return self.inner.create_module(spec)

    def exec_module(self, module):
        self.inner.exec_module(module)
        if Path(module.__file__).resolve().parent.name == "layered-networks":
            wrap_deck_module(module)


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name != "deck":
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is not None and spec.loader is not None:
            spec.loader = _Loader(spec.loader)
        return spec


def main(argv):
    if "--" not in argv:
        raise SystemExit(__doc__)
    k = argv.index("--")
    opts = dict(a.split("=", 1) for a in argv[:k])
    if set(opts) - {"temp", "corner", "log"}:
        raise SystemExit(f"condwrap: unknown option(s) {sorted(set(opts) - {'temp', 'corner', 'log'})}")
    script, rest = argv[k + 1], argv[k + 2:]
    if "temp" in opts:
        t = float(opts["temp"])
        STATE["temp"] = int(t) if t == int(t) else t     # 27 -> "27", as config.json writes it
    if "corner" in opts:
        if opts["corner"] not in CORNERS:
            raise SystemExit(f"condwrap: corner must be one of {CORNERS}")
        STATE["corner"] = opts["corner"]
    STATE["log"] = opts.get("log")
    if STATE["temp"] is not None or STATE["corner"] is not None:
        sys.meta_path.insert(0, _Finder())
    sys.argv = [script] + rest
    sys.path[0] = str(Path(script).resolve().parent)
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main(sys.argv[1:])
