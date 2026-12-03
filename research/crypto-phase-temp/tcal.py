"""Wrapper (development only, exploratory, not preregistered): the v7 terminal-only calibration (termtrim.cmd_calib, unchanged)
at a chosen simulator temperature. The committed files are imported, not modified.

  tcal.py SPEC SEED OUTDIR TEMP_C [noise_seed=N] [phases=0,1]

The temperature enters through the config only: cfg["circuit"]["temperature"] -> deck.build writes ".option temp=T".
The pdk path is research/circuit/pdk (research/circuit/fetch_pdk.sh), or $PT_PDK (a clone at the same pinned commit).
The noise shim is compiled into $PT_BUILD (default: OUTDIR/../../build), never into a code tree. After the run the wrapper checks that the
session deck carries the requested ".option temp=" line, and records it in OUTDIR/TEMP_CHECK.json.
"""
import json
import os
from pathlib import Path
import re
import sys

REPO = Path(__file__).resolve().parents[1]
PDK = Path(os.environ.get("PT_PDK", REPO / "circuit" / "pdk")).resolve()
sys.path.insert(0, str(REPO / "layered-networks"))
sys.path.insert(0, str(REPO / "self-trim-sim"))
import stage_d  # noqa: E402
import termtrim  # noqa: E402


def main(spec, seed, outdir, temp, *opts):
    temp = float(temp)
    orig = stage_d.config

    def config(overlay):
        cfg, ov = orig(overlay)
        cfg["circuit"]["temperature"] = int(temp) if temp == int(temp) else temp
        cfg["circuit"]["pdk"] = str(PDK)
        return cfg, ov
    stage_d.config = config
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    kw = dict(o.split("=", 1) for o in opts)
    args = [f"phases={kw.get('phases', '0,1')}"]
    build = Path(os.environ.get("PT_BUILD", out.resolve().parent.parent / "build"))
    build.mkdir(parents=True, exist_ok=True)
    if "noise_seed" in kw:
        args += [f"noise_seed={kw['noise_seed']}", f"build={build}"]
    termtrim.cmd_calib(str(REPO / "layered-networks" / spec), seed, str(out), *args)
    deck = (out / "session" / "input.spice").read_text()
    lines = re.findall(r"(?m)^\.option temp=(\S+)$", deck)
    n_noise = deck.count("trnoise(")
    chk = dict(requested=temp, option_lines=lines, ok=len(lines) == 1 and float(lines[0]) == temp,
               trnoise_sources=n_noise, noise_seed=kw.get("noise_seed"))
    (out / "TEMP_CHECK.json").write_text(json.dumps(chk, indent=1) + "\n")
    print(json.dumps(chk))
    assert chk["ok"], chk


if __name__ == "__main__":
    main(*sys.argv[1:])
