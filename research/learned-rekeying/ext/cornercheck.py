"""Is the mismatch draw the same in every SKY130 process corner? Development only.

  python3 -B cornercheck.py INSTANCE OUT.json        e.g. XOR3_10738 CORNER_CHECK.json

For corners X in tt, ss, ff, sf, fs, the instance's deck is built twice, with section X_mm (mismatch) and X (none),
and research/temperature-study/mmcheck.py's probe prints, after `setseed SEED` and `reset`, the model parameters
vth0, u0 and toxe of six transistors (R cell and inverter). The draw is the same in every corner when the mismatch
part is: vth0(X_mm) - vth0(X), additive, and (toxe(X_mm) - toxe(X)) / toxe(X), proportional, are equal in the five
corners within the printed precision (ngspice prints 6 significant digits). u0 carries no mismatch here.
Exit 1 if a difference exceeds that precision.
"""
import copy
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LN = ROOT / "research" / "layered-networks"
sys.path.insert(0, str(LN))
sys.path.insert(0, str(ROOT / "research" / "temperature-study"))
import instrument  # noqa: E402
import mmcheck  # noqa: E402
import noise3  # noqa: E402
import spec as specmod  # noqa: E402

CORNERS = ("tt", "ss", "ff", "sf", "fs")


def res(s):
    x = abs(float(s))
    return 0.0 if x == 0 else 10 ** (math.floor(math.log10(x)) - 5)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    inst, outp = argv
    tag, seed = inst.split("_")
    s = specmod.load(str(LN / "specs" / f"{tag.lower()}.json"))
    cfg0 = noise3._cfg("config_inverter_c5.json")
    pdk, circ = ROOT / "research" / "circuit" / "pdk", ROOT / "research" / "circuit"
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        secs = [x + m for x in CORNERS for m in ("_mm", "")]
        for sec in secs:
            c = copy.deepcopy(cfg0)
            c["circuit"]["section"] = sec
            (td / f"deck_{sec}.spice").write_text(instrument.deck_text(s, c))
        with ThreadPoolExecutor(4) as ex:
            raw = dict(zip(secs, ex.map(lambda sec: mmcheck.probe(td / f"deck_{sec}.spice", int(seed), pdk,
                                                                  circ / "blocks.spice", circ / "spiceinit.txt"),
                                        secs)))
    rows, ok, worst = [], True, 0.0
    for d in mmcheck.DEVICES:
        for p, rel in (("vth0", False), ("toxe", True)):
            vals = {}
            for x in CORNERS:
                a, b = raw[x + "_mm"]["values"][d]["model"][p], raw[x]["values"][d]["model"][p]
                dl, err = float(a) - float(b), res(a) + res(b)
                if rel:
                    dl, err = dl / float(b), err / float(b)
                vals[x] = (dl, err)
            q = max(abs(vals[x][0] - vals["tt"][0]) / (vals[x][1] + vals["tt"][1]) for x in CORNERS[1:])
            worst, ok = max(worst, q), ok and q <= 1
            rows.append(dict(device=d, param=p, kind="relative" if rel else "additive",
                             mismatch={x: vals[x][0] for x in CORNERS}, worst_over_precision=round(q, 3)))
    out = dict(instance=inst, seed=int(seed), corners=CORNERS, same_draw_in_every_corner=ok,
               worst_difference_over_printed_precision=round(worst, 3), rows=rows,
               raw={k: v["values"] for k, v in raw.items()})
    Path(outp).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(dict(same_draw_in_every_corner=ok, worst_difference_over_printed_precision=round(worst, 3))))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
