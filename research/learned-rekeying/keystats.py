"""Key statistics from campaign v6's own records (no new simulation). Development only, not preregistered.

  python3 -I keystats.py [OUT.json]          (default KEYSTATS.json; fetches the evidence branches like campaign_gaps.py)

The bit of a cell is the sign of its end gap u[port 1] - u[port 2] at the end of training in the noiseless network run
N0 (the last slot); a cell abstains when |end gap| <= 0.5 mV (the margin of campaign v6's claims). For each family
(XOR3, ANDOR3, NOT1), each cell position and each gate type:
- bias: the share of + among the cells that do not abstain, with a 95 % Wilson interval;
- abstention: the share of cells with |end gap| <= 0.5 mV;
- entropy: Shannon and min-entropy of one bit, from its bias;
- the same for the sign of the gap before training (scan u0 of stage D), i.e. the bit a masked cell keeps.
Within one network: for each pair of cells, the agreement of their bits against the agreement expected if they were
independent (phi coefficient). Between instances of one family: the fractional Hamming distance of their bit vectors,
over the cells where neither abstains (ideal 0.5). Under noise: the share of cells whose end sign in N1, N2, N3
equals N0's, apart from abstentions.
These are statistics of one simulated design, over 168 instances; they say nothing on silicon.
"""
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import campaign_gaps as cg  # noqa: E402

MARGIN_V = 0.5e-3
SPECS = HERE.parent / "layered-networks" / "specs"


def gates(tag):
    s = json.loads((SPECS / f"{tag.lower()}.json").read_text())
    return {f"c{k}_{i}": n["gate"] for k, layer in enumerate(s["layers"], 1) for i, n in enumerate(layer["nodes"])}


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def entropies(p):
    if p is None:
        return None, None
    h = 0.0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
    return round(h, 3), round(-math.log2(max(p, 1 - p)), 3)


def summarize(bits):
    """bits: list of +1/-1/0 (0 = abstain)."""
    n = len(bits)
    kept = [b for b in bits if b]
    k = sum(1 for b in kept if b > 0)
    p = k / len(kept) if kept else None
    sh, mn = entropies(p)
    return dict(cells=n, abstain=n - len(kept), abstain_share=round((n - len(kept)) / n, 3) if n else None,
                plus=k, kept=len(kept), p_plus=round(p, 3) if p is not None else None, p_plus_ci95=wilson(k, len(kept)),
                shannon_bits=sh, min_entropy_bits=mn)


def sgn(x):
    return 0 if abs(x) <= MARGIN_V else (1 if x > 0 else -1)


def main(argv):
    out = Path(argv[0]) if argv else HERE / "KEYSTATS.json"
    data = cg.load()
    rows = []                                    # one per (instance, cell)
    for inst, d in sorted(data.items()):
        n0 = cg.done(d, "N0")
        if not n0:
            continue
        tag = inst.split("_")[0]
        g = gates(tag)
        u0 = d["D"]["scans"]["u0"]
        last = n0["slots"][-1]["u"]
        noisy = {r: cg.done(d, r) for r in ("N1", "N2", "N3")}
        for c in sorted(last):
            end = last[c][0] - last[c][1]
            pre = u0[c][0] - u0[c][1]
            row = dict(instance=inst, family=tag, cell=c, gate=g.get(c, "?"), end_gap_mV=round(end * 1e3, 4),
                       pre_gap_mV=round(pre * 1e3, 4), bit=sgn(end), pre_bit=sgn(pre))
            for r, rec in noisy.items():
                if rec:
                    lu = rec["slots"][-1]["u"][c]
                    row[f"bit_{r}"] = sgn(lu[0] - lu[1])
            rows.append(row)
    res = dict(source="campaign v6 evidence branches (D/record.json scans.u0; N0..N3 last slot)", margin_mV=0.5,
               instances=len({r["instance"] for r in rows}), cells=len(rows),
               by_family={}, by_position={}, by_gate={}, pre_training_by_gate={}, within_network={}, uniqueness={},
               noise_reliability={})
    groups = defaultdict(list)
    for r in rows:
        groups[("family", r["family"])].append(r)
        groups[("position", f"{r['family']}:{r['cell']}:{r['gate']}")].append(r)
        groups[("gate", r["gate"])].append(r)
    for (kind, key), rs in sorted(groups.items()):
        s = summarize([r["bit"] for r in rs])
        {"family": res["by_family"], "position": res["by_position"], "gate": res["by_gate"]}[kind][key] = s
        if kind == "gate":
            res["pre_training_by_gate"][key] = summarize([r["pre_bit"] for r in rs])
    # within one network: pairwise agreement of bits
    by_inst = defaultdict(dict)
    for r in rows:
        by_inst[r["instance"]][r["cell"]] = r
    for fam in ("XOR3", "ANDOR3"):
        insts = [i for i in by_inst if i.startswith(fam + "_")]
        cells = sorted(by_inst[insts[0]]) if insts else []
        pairs = {}
        for a, b in itertools.combinations(cells, 2):
            both = [(by_inst[i][a]["bit"], by_inst[i][b]["bit"]) for i in insts
                    if by_inst[i][a]["bit"] and by_inst[i][b]["bit"]]
            n = len(both)
            if n < 3:
                continue
            pa = sum(1 for x, _ in both if x > 0) / n
            pb = sum(1 for _, y in both if y > 0) / n
            agree = sum(1 for x, y in both if x == y) / n
            expect = pa * pb + (1 - pa) * (1 - pb)
            n11 = sum(1 for x, y in both if x > 0 and y > 0)
            den = math.sqrt(pa * (1 - pa) * pb * (1 - pb)) if 0 < pa < 1 and 0 < pb < 1 else 0
            phi = (n11 / n - pa * pb) / den if den else None
            pairs[f"{a}-{b}"] = dict(n=n, agree=round(agree, 3), agree_if_independent=round(expect, 3),
                                     phi=round(phi, 3) if phi is not None else None)
        res["within_network"][fam] = pairs
    # uniqueness between instances of one family
    for fam in ("XOR3", "ANDOR3"):
        insts = sorted(i for i in by_inst if i.startswith(fam + "_"))
        for label, keep in (("all_cells", lambda r: True), ("without_copy", lambda r: r["gate"] != "copy")):
            hd = []
            for a, b in itertools.combinations(insts, 2):
                common = [c for c in by_inst[a] if keep(by_inst[a][c]) and by_inst[a][c]["bit"] and c in by_inst[b]
                          and by_inst[b][c]["bit"]]
                if common:
                    hd.append(sum(1 for c in common if by_inst[a][c]["bit"] != by_inst[b][c]["bit"]) / len(common))
            if hd:
                m = sum(hd) / len(hd)
                sd = math.sqrt(sum((x - m) ** 2 for x in hd) / len(hd))
                res["uniqueness"][f"{fam}:{label}"] = dict(pairs=len(hd), mean_fractional_hd=round(m, 3),
                                                           sd=round(sd, 3), ideal=0.5)
    # reliability under the three noisy re-reads
    for r_ in ("N1", "N2", "N3"):
        pairs = [(r["bit"], r[f"bit_{r_}"]) for r in rows if f"bit_{r_}" in r and r["bit"] and r[f"bit_{r_}"]]
        res["noise_reliability"][r_] = dict(cells=len(pairs), same_sign=sum(1 for a, b in pairs if a == b),
                                            share=round(sum(1 for a, b in pairs if a == b) / len(pairs), 4)
                                            if pairs else None)
    res["rows"] = rows
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(f"{res['instances']} instances, {res['cells']} cells")
    for k in ("by_gate", "pre_training_by_gate", "by_family"):
        print(k)
        for key, s in res[k].items():
            print(f"   {key}: n={s['cells']} abstain={s['abstain_share']} p(+)={s['p_plus']} {s['p_plus_ci95']} "
                  f"H={s['shannon_bits']} Hmin={s['min_entropy_bits']}")
    print("by_position")
    for key, s in res["by_position"].items():
        print(f"   {key}: n={s['cells']} abstain={s['abstain_share']} p(+)={s['p_plus']} {s['p_plus_ci95']} H={s['shannon_bits']}")
    print("within_network", json.dumps(res["within_network"]))
    print("uniqueness", json.dumps(res["uniqueness"]))
    print("noise_reliability", json.dumps(res["noise_reliability"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
