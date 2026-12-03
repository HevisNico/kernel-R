"""Run one frozen kernel-R script with the simulator temperature and/or the memory preset overridden.
Development only, not preregistered. The frozen files are run unchanged (runpy); nothing in a code tree is modified.

  krwrap.py [temp=T] [preset=PRESET.json] [log=WRAP_LOG.jsonl] -- SCRIPT [ARGS...]

How the override enters. Every layered-network deck is built by `deck.build(s, cfg)` of the tree the script runs
from (research/layered-networks/deck.py; identical in the freeze and noise trees). An import hook wraps that one
function, in this process only:
- temp=T: build() receives a deep copy of cfg with cfg["circuit"]["temperature"] = T, so the deck's single
  `.option temp=` line (deck.py line 120) carries T. Nothing else in cfg changes.
- preset=FILE: FILE is {"format": "kr-preset/1", "vinit": {"c1_0": [v_port1, v_port2], ...}}. In the built text, each
  line `vinit<cell><port> vinit<cell><port> 0 <cfg vinit>` is replaced by the same line with the given voltage (the
  integrator's preset target, cell.spice `bdrv`/`srst`, released at 2.1 us). Each line must occur exactly once;
  otherwise the build raises (no silent fallback).
Without temp= and preset= the hook is not installed and the script runs exactly as frozen.

The wrapper writes one JSON line per wrapped build() call to log= (pid, deck.py path and sha256, temperature written,
preset applied), so a run can be checked afterwards to have gone through the override. The temperature of the decks
actually simulated is checked separately on the files (tchain.py check_decks).

Subprocesses: the hook lives in this process only. The frozen stage scripts build their decks in-process; the
inverter kit (indeck_noise4.py -> invinst.indeck) receives the deck text as a file and copies its `.option` lines
unchanged, so it inherits the temperature from the deck file, which check_decks verifies.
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

STATE = dict(temp=None, preset=None, log=None)


def _log(rec):
    if STATE["log"]:
        with open(STATE["log"], "a") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")


def apply_preset(text, preset, cfg_vinit):
    """The deck text with every listed cell port's vinit source set to the preset voltage."""
    for cell, volts in sorted(preset["vinit"].items()):
        for p, v in zip((1, 2), volts):
            old = f"vinit{cell}{p} vinit{cell}{p} 0 {cfg_vinit:.12g}\n"
            n = text.count(old)
            if n != 1:
                raise RuntimeError(f"krwrap preset: {old.strip()!r} occurs {n} times in the deck, expected 1")
            text = text.replace(old, f"vinit{cell}{p} vinit{cell}{p} 0 {float(v):.12g}\n")
    return text


def wrap_deck_module(mod):
    if getattr(mod, "_krwrap", False):
        return
    orig = mod.build
    path = Path(mod.__file__).resolve()
    dsha = hashlib.sha256(path.read_bytes()).hexdigest()

    def build(s, cfg):
        c2 = copy.deepcopy(cfg)
        if STATE["temp"] is not None:
            c2["circuit"]["temperature"] = STATE["temp"]
        text = orig(s, c2)
        if STATE["preset"] is not None:
            text = apply_preset(text, STATE["preset"], cfg["circuit"]["vinit"])
        lines = re.findall(r"(?m)^\.option temp=(\S+)$", text)
        _log(dict(pid=os.getpid(), deck_py=str(path), deck_py_sha256=dsha, temp_lines=lines,
                  temp_requested=STATE["temp"], preset=STATE["preset"] is not None))
        return text
    mod.build = build
    mod._krwrap = True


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
    script, rest = argv[k + 1], argv[k + 2:]
    if "temp" in opts:
        t = float(opts["temp"])
        STATE["temp"] = int(t) if t == int(t) else t     # 27 -> "27", as config.json writes it
    if "preset" in opts:
        STATE["preset"] = json.loads(Path(opts["preset"]).read_text())
        assert STATE["preset"].get("format") == "kr-preset/1", "preset: format must be kr-preset/1"
    STATE["log"] = opts.get("log")
    if STATE["temp"] is not None or STATE["preset"] is not None:
        sys.meta_path.insert(0, _Finder())
    sys.argv = [script] + rest
    sys.path[0] = str(Path(script).resolve().parent)
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main(sys.argv[1:])
