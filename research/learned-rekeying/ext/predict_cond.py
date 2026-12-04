"""Predictions at one condition, from that condition's own stage D only, before any variant run at it.

  python3 -I predict_cond.py CHAIN_OUT INSTANCE TEMP CORNER OUT.json

CHAIN_OUT is the folder that condchain.py chain wrote (D/record.json, D/fit_d.json). The model is predict.py's
(the folder above), applied to that stage D instead of v6's:
  final gap = gap0 - n1*D1 + n2*D2
gap0 = scans.u0, D_p = scans.D, n_p = the silent reads of the stage-D words on the units that write port p. Variants:
ref (the campaign's calendar), mask_or_g1, mask_out. `u0_reference` (scans.u0) is what every noiseless run at the
condition must start from, bit for bit (same deck, same seed, same condition). Writes OUT.json and OUT.json.sha256.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

MASKS = {"mask_or_g1": {("c2_0", 1)}, "mask_out": {("c3_0", 0)}}
VARIANTS = ("ref", "mask_or_g1", "mask_out")


def cells_for(D, fit, drop):
    gates = {c["cell"]: c["gate"] for c in fit["cells"]}
    u0, dose = D["scans"]["u0"], D["scans"]["D"]
    units = {}
    for key, w in D["words"].items():
        layer, i, g = map(int, key.split("/"))
        units[(f"c{layer}_{i}", g)] = w
    cells = {}
    for c, (a, b) in u0.items():
        n, words = {1: 0, 2: 0}, {}
        for (cc, g), w in units.items():
            if cc != c or (cc, g) in drop:
                continue
            words[str(g)] = w
            s = w.count("s")
            if gates[c] == "both":
                n[1] += s
                n[2] += s
            elif gates[c] == "either":
                n[g + 1] += s
            elif gates[c] == "copy":
                n[1] += s
            else:
                raise ValueError(gates[c])
        gap = (a - b) - n[1] * dose.get(f"{c}/1", 0.0) + n[2] * dose.get(f"{c}/2", 0.0)
        cells[c] = dict(words=words, writes={"1": n[1], "2": n[2]}, final_gap_mV=gap * 1e3,
                        sign="+" if gap > 0 else "-", gap0_mV=(a - b) * 1e3)
    return cells


def main(argv):
    if len(argv) != 5:
        print(__doc__)
        return 2
    chain, inst, temp, corner, outp = Path(argv[0]), argv[1], argv[2], argv[3], Path(argv[4])
    D = json.loads((chain / "D" / "record.json").read_text())
    fit = json.loads((chain / "D" / "fit_d.json").read_text())
    if D.get("status") != "done":
        print(json.dumps(dict(status="no prediction", why=f"stage D status {D.get('status')!r}")))
        return 1
    files = {rel: hashlib.sha256((chain / rel).read_bytes()).hexdigest() for rel in ("D/record.json", "D/fit_d.json")}
    variants = {v: cells_for(D, fit, MASKS.get(v, set())) for v in VARIANTS}
    for v in VARIANTS:
        for c, x in variants[v].items():
            x["differs_from_ref"] = x["sign"] != variants["ref"][c]["sign"]
    res = dict(what="predictions at one condition from that condition's stage D only, before any variant run",
               instance=inst, temp=float(temp), corner=corner, files=files, u0_reference=D["scans"]["u0"],
               calibration_words=D["words"], variants=variants,
               written_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    b = (json.dumps(res, indent=1) + "\n").encode()
    outp.write_bytes(b)
    Path(str(outp) + ".sha256").write_text(f"{hashlib.sha256(b).hexdigest()}  {outp.name}\n")
    print(json.dumps({v: "".join(x["sign"] for x in cells.values()) for v, cells in variants.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
