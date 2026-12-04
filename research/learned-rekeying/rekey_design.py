"""Re-keying design study from campaign v6's calibration (no new simulation). Development only, not preregistered.

  python3 -I rekey_design.py [OUT.json]        (default REKEY_DESIGN.json)

The bit of a cell after a training choice follows the linear model that predict.py uses and that phase 1 held on
every cell: final gap = gap0 - n1*D1 + n2*D2. Here n_p is the number of silent reads of the calibration words on the
trained units that write port p; a masked unit writes nothing. A cell abstains when |final gap| <= 0.5 mV.
Training choices per gate:
- both:   T (unit trained: both ports written n times) | M (masked);
- either: T (both units) | P1 (group 0 only: port 1) | P2 (group 1 only: port 2) | M (none);
- copy:   T (port 1) | M (masked).
Per gate and per choice: bias of the bit, abstention. Between two choices: how often the bit differs (re-keyability).
For a choice made by a public selector bit s (s=0 -> choice A, s=1 -> choice B), the bit r(s) is read as a
challenge-response:
- P(r(0) != r(1)): how much the key changes with s;
- the bias of r over (instances, s);
- H(r | s): how much of r an attacker who knows s still cannot predict (1 bit = all from fabrication, 0 = r is a
  function of s alone). For one cell type and a fair s, H(r | s) = mean over s of the binary entropy of P(r=+ | s).
Statistics over campaign v6's calibrated cells (all families together, by gate). One simulated design; not silicon.
"""
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import campaign_gaps as cg  # noqa: E402

MARGIN_V = 0.5e-3
CHOICES = {"both": ("T", "M"), "either": ("T", "P1", "P2", "M"), "copy": ("T", "M")}


def h2(p):
    return 0.0 if p in (0.0, 1.0) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def sgn(g):
    return 0 if abs(g) <= MARGIN_V else (1 if g > 0 else -1)


def cell_bits(gate, gap0, d1, d2, units):
    """units: {group: number of silent reads}. Returns {choice: final gap (V)}."""
    n0, n1 = units.get(0, 0), units.get(1, 0)
    if gate == "both":
        return {"T": gap0 - n0 * d1 + n0 * d2, "M": gap0}
    if gate == "either":
        return {"T": gap0 - n0 * d1 + n1 * d2, "P1": gap0 - n0 * d1, "P2": gap0 + n1 * d2, "M": gap0}
    if gate == "copy":
        return {"T": gap0 - n0 * d1, "M": gap0}
    raise ValueError(gate)


def main(argv):
    out = Path(argv[0]) if argv else HERE / "REKEY_DESIGN.json"
    data = cg.load()
    cells = defaultdict(list)                # gate -> [ {choice: gap} ]
    for inst, d in sorted(data.items()):
        fit = d.get("fit")
        if not fit:
            continue
        gates = {c["cell"]: c["gate"] for c in fit["cells"]}
        u0, dose = d["D"]["scans"]["u0"], d["D"]["scans"]["D"]
        units = defaultdict(dict)
        for key, w in d["D"]["words"].items():
            layer, i, g = map(int, key.split("/"))
            units[f"c{layer}_{i}"][g] = w.count("s")
        for c, (a, b) in u0.items():
            g = gates[c]
            cells[g].append(dict(instance=inst, cell=c, **cell_bits(g, a - b, dose.get(f"{c}/1", 0.0),
                                                                    dose.get(f"{c}/2", 0.0), units[c])))
    res = dict(source="campaign v6 D/record.json (scans.u0, scans.D, words) and D/fit_d.json (gates)", margin_mV=0.5,
               per_choice={}, between_choices={}, selector={})
    for g, rows in sorted(cells.items()):
        res["per_choice"][g] = {}
        for ch in CHOICES[g]:
            bits = [sgn(r[ch]) for r in rows]
            kept = [b for b in bits if b]
            p = sum(1 for b in kept if b > 0) / len(kept) if kept else None
            res["per_choice"][g][ch] = dict(cells=len(rows), abstain_share=round(1 - len(kept) / len(rows), 3),
                                            p_plus=round(p, 3) if p is not None else None,
                                            shannon_bits=round(h2(p), 3) if p is not None else None)
        res["between_choices"][g] = {}
        res["selector"][g] = {}
        chs = CHOICES[g]
        for i, a in enumerate(chs):
            for b in chs[i + 1:]:
                both = [(sgn(r[a]), sgn(r[b])) for r in rows if sgn(r[a]) and sgn(r[b])]
                differ = sum(1 for x, y in both if x != y) / len(both) if both else None
                res["between_choices"][g][f"{a}-{b}"] = dict(cells=len(both),
                                                             differ_share=round(differ, 3) if differ is not None else None)
                pa = sum(1 for x, _ in both if x > 0) / len(both) if both else None
                pb = sum(1 for _, y in both if y > 0) / len(both) if both else None
                if both:
                    p_all = (pa + pb) / 2
                    res["selector"][g][f"s0={a},s1={b}"] = dict(
                        cells=len(both), p_change=round(differ, 3), p_plus_overall=round(p_all, 3),
                        H_r=round(h2(p_all), 3), H_r_given_s=round((h2(pa) + h2(pb)) / 2, 3),
                        p_plus_given_s0=round(pa, 3), p_plus_given_s1=round(pb, 3))
    out.write_text(json.dumps(res, indent=1) + "\n")
    for g in res["per_choice"]:
        print(f"== {g}")
        for ch, s in res["per_choice"][g].items():
            print(f"   choice {ch}: n={s['cells']} abstain={s['abstain_share']} p(+)={s['p_plus']} H={s['shannon_bits']}")
        for k, s in res["selector"][g].items():
            print(f"   selector {k}: P(change)={s['p_change']} p(+)={s['p_plus_overall']} H(r)={s['H_r']} "
                  f"H(r|s)={s['H_r_given_s']}  [p(+|s0)={s['p_plus_given_s0']}, p(+|s1)={s['p_plus_given_s1']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
