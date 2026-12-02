"""The injected noise model (noise2's R-cell noise, noise3's inverter noise, the fakepid seed shim) installed around a
session of this folder's tools. Development only. noise2.py and noise3.py of research/layered-networks (byte-identical
to the noise worktree's at the template's noise_commit) are imported unchanged; the shim is compiled into BUILD (a
scratch folder), never into a code tree.

  install(seed, build, scale=1.0)  -> restores with the returned function
"""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))


def install(s, seed, build, scale=1.0):
    import deck as deckmod
    import instrument
    import noise2
    import noise3
    cells, invs = deckmod.names(s)
    orig = instrument.deck_text
    instrument.deck_text = lambda s_, c_: noise3.inverter_lines(noise2.noisy_text(orig(s_, c_), cells, scale), invs, scale)
    saved = {k: os.environ.get(k) for k in ("LD_PRELOAD", "FAKEPID")}
    os.environ.update(LD_PRELOAD=str(noise2.shim(Path(build))), FAKEPID=str(int(seed)))

    def restore():
        instrument.deck_text = orig
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return restore
