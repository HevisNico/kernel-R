"""The mismatch draw does not depend on the temperature. Development only.

  mmcheck.py SEED PDK OUT.json DECK_T1.spice DECK_T2.spice ...

For each deck (the same network built at different temperatures), ngspice 42 runs, as the session does,
`setseed SEED` then `reset`, an operating point, and prints, for a fixed list of transistors (R-cell and inverter):
- the model parameters vth0, u0, toxe of the instance's own model card (the tt_mm section draws a per-instance
  mismatch into these; they do not depend on the temperature) -- these must be identical at every temperature;
- the operating threshold vth (depends on the temperature) -- a positive control that the temperature took effect.
Writes OUT.json and prints a table. Exit 1 if a model parameter differs between decks.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DEVICES = ["m.xc1_0.x1.xmin.msky130_fd_pr__nfet_01v8", "m.xc1_0.x1.xmout.msky130_fd_pr__nfet_01v8",
           "m.xc1_0.x2.xmout.msky130_fd_pr__nfet_01v8", "m.xc1_0.x1.xmdis.msky130_fd_pr__nfet_01v8",
           "m.xn0.xmh1.msky130_fd_pr__nfet_01v8", "m.xn0.xmj1.msky130_fd_pr__pfet_01v8"]
PARAMS = ("vth0", "u0", "toxe")


def probe(deck, seed, pdk, blocks, spiceinit):
    text = Path(deck).read_text()
    temp = re.findall(r"(?m)^\.option temp=(\S+)$", text)
    ctl = ["set numdgt=16", f"setseed {seed}", "reset", "op"]
    for d in DEVICES:
        ctl.append(f"showmod {d} : {' '.join(PARAMS)}")
        ctl.append(f"print @{d}[vth]")
    body = text.replace("\n.end\n", "\n.control\n" + "\n".join(ctl) + "\nquit\n.endc\n.end\n")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "pdk").symlink_to(Path(pdk).resolve(), target_is_directory=True)
        (td / "blocks.spice").write_text(Path(blocks).read_text())
        (td / ".spiceinit").write_text(Path(spiceinit).read_text())
        (td / "mm.spice").write_text(body)
        out = subprocess.run(["ngspice", "-b", "mm.spice"], cwd=td, capture_output=True, text=True, timeout=900).stdout
    vals, k = {}, 0
    blocks_ = re.split(r"(?m)^\s*BSIM4v5 models", out)[1:]
    vths = re.findall(r"(?m)^@(m\.\S+)\[vth\] = (\S+)$", out)
    assert len(blocks_) == len(DEVICES) == len(vths), (len(blocks_), len(vths), out[-2000:])
    for d, b, (dn, vth) in zip(DEVICES, blocks_, vths):
        p = {m.group(1): m.group(2) for m in re.finditer(r"(?m)^\s+(vth0|u0|toxe)\s+(\S+)$", b)}
        vals[d] = dict(model={x: p.get(x) for x in PARAMS}, vth_op=vth)
    return dict(deck=str(deck), temp=temp, values=vals)


def main(seed, pdk, outp, *decks):
    deck0 = Path(decks[0])
    here = deck0.parent
    blocks = next(p for p in (here / "blocks.spice", Path(pdk).parent / "blocks.spice") if p.exists())
    spiceinit = next(p for p in (here / ".spiceinit", Path(pdk).parent / "spiceinit.txt") if p.exists())
    rows = [probe(d, seed, pdk, blocks, spiceinit) for d in decks]
    same = all(r["values"][d]["model"] == rows[0]["values"][d]["model"] for r in rows for d in DEVICES)
    vth_differs = all(len({r["values"][d]["vth_op"] for r in rows}) == len(rows) for d in DEVICES)
    res = dict(seed=int(seed), devices=DEVICES, params=PARAMS, rows=rows, model_params_identical=same,
               vth_op_differs_per_temperature=vth_differs)
    Path(outp).write_text(json.dumps(res, indent=1) + "\n")
    print("device / param".ljust(52) + "".join(f"T={r['temp'][0]:>6}".rjust(18) for r in rows))
    for d in DEVICES:
        for x in PARAMS + ("vth_op",):
            v = [r["values"][d]["model"][x] if x != "vth_op" else r["values"][d]["vth_op"] for r in rows]
            print(f"{d[2:]:44} {x:7}" + "".join(f"{float(a):18.10g}" for a in v))
    print(json.dumps(dict(model_params_identical=same, vth_op_differs_per_temperature=vth_differs)))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
