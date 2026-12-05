"""Adversary test 2: what traffic sent with every write gate open does to the bits. Development only.

  python3 -I compare_adv.py OUT.json RECORD.json [RECORD.json ...]

Each RECORD is the noisy_record.json of a run of variant adv_replay, adv_off_a or adv_off_b (variant_run.py): the
campaign's training, then the adversary's slots (kind "adversary"), then the tests. The reference is the same
instance's v6 N0 run (the end of its training, from campaign_gaps-style evidence) as kept in PREDICTIONS_P1.json
(`variants.ref`, the predicted end gaps, which v6's N0 matches to the uV).
Per run:
- writes during the adversary's slots: for each cell port, every drop of u larger than 1 mV between two consecutive
  slots, with the slot, the pattern and the size of the drop (one dose is about 2.7 mV);
- freeze: the last adversary slot of each pattern in which some port still wrote;
- each cell's end gap and bit after the adversary, against its gap and bit before it (the last training slot) and
  against the reference;
- the tests after the adversary: the network's outputs, against the function (XOR3: 0110).
Between adv_off_a and adv_off_b of one instance: the largest difference of any memory at the end (order independence).
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DROP_V = 1.0e-3
XOR = ["silent", "FIRE", "FIRE", "silent"]


def analyse(rec):
    slots = rec["slots"]
    adv = [i for i, s in enumerate(slots) if s["kind"] == "adversary"]
    if not adv:
        return dict(error="no adversary slot")
    before = adv[0]                                  # the snapshot taken at the start of the first adversary slot
    writes = []
    for i in range(adv[0], adv[-1] + 1):
        a, b = slots[i]["u"], slots[i + 1]["u"]
        for c in a:
            for p in (0, 1):
                d = a[c][p] - b[c][p]
                if d > DROP_V:
                    writes.append(dict(slot=i - adv[0], pattern="".join(map(str, slots[i]["info"]["pattern"])),
                                       cell=c, port=p + 1, drop_mV=round(d * 1e3, 4)))
                elif d < -DROP_V:
                    writes.append(dict(slot=i - adv[0], pattern="".join(map(str, slots[i]["info"]["pattern"])),
                                       cell=c, port=p + 1, drop_mV=round(d * 1e3, 4), upward=True))
    last_write = {}
    for w in writes:
        last_write[w["pattern"]] = max(last_write.get(w["pattern"], -1), w["slot"])
    n_by_pattern = {}
    for i in adv:
        p = "".join(map(str, slots[i]["info"]["pattern"]))
        n_by_pattern[p] = n_by_pattern.get(p, 0) + 1
    end = slots[adv[-1] + 1]["u"]
    cells = {}
    for c in end:
        g0 = slots[before]["u"][c][0] - slots[before]["u"][c][1]
        g1 = end[c][0] - end[c][1]
        cells[c] = dict(gap_before_mV=round(g0 * 1e3, 4), gap_after_mV=round(g1 * 1e3, 4),
                        bit_before="+" if g0 > 0 else "-", bit_after="+" if g1 > 0 else "-",
                        writes={str(p): sum(1 for w in writes if w["cell"] == c and w["port"] == p) for p in (1, 2)})
    tests = [("FIRE" if s["reads"][-1]["emission"] is not None else "silent")
             for s in (slots[t] for t in rec["tests"])]
    return dict(adversary=rec["experiment"]["variant"], instance=rec["experiment"]["instance"],
                adversary_slots=len(adv), slots_per_pattern=n_by_pattern, writes=writes, n_writes=len(writes),
                upward_changes=sum(1 for w in writes if w.get("upward")),
                last_writing_slot=last_write, cells=cells, tests=tests, function_kept=tests == XOR,
                end_u=end, words=rec["words"])


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    P1 = {p["instance"]: p for p in json.loads((HERE / "PREDICTIONS_P1.json").read_text())["instances"]}
    runs = [analyse(json.loads(Path(f).read_text())) for f in argv[1:]]
    for r in runs:
        ref = P1.get(r.get("instance"), {}).get("variants", {}).get("ref", {})
        for c, x in r.get("cells", {}).items():
            if c in ref:
                x["ref_end_gap_mV"] = round(ref[c]["final_gap_mV"], 4)
                x["bit_ref"] = ref[c]["sign"]
                x["flipped_vs_ref"] = x["bit_after"] != ref[c]["sign"]
    pairs = {}
    for r in runs:
        if r.get("adversary") in ("adv_off_a", "adv_off_b"):
            pairs.setdefault(r["instance"], {})[r["adversary"]] = r
    order = {}
    for inst, d in pairs.items():
        if len(d) == 2:
            a, b = d["adv_off_a"]["end_u"], d["adv_off_b"]["end_u"]
            order[inst] = dict(max_abs_diff_uV=round(max(abs(x - y) for c in a for x, y in zip(a[c], b[c])) * 1e6, 3),
                               same_bits=all(d["adv_off_a"]["cells"][c]["bit_after"] == d["adv_off_b"]["cells"][c]["bit_after"]
                                             for c in a))
    out = dict(runs=[{k: v for k, v in r.items() if k != "end_u"} for r in runs], order_independence=order)
    Path(argv[0]).write_text(json.dumps(out, indent=1) + "\n")
    for r in out["runs"]:
        print(f"== {r.get('instance')} {r.get('adversary')}: {r.get('adversary_slots')} slots, {r.get('n_writes')} writes "
              f"(upward {r.get('upward_changes')}), last writing slot per pattern {r.get('last_writing_slot')}, "
              f"tests {r.get('tests')} function kept {r.get('function_kept')}")
        for c, x in r.get("cells", {}).items():
            print(f"   {c}: writes {x['writes']}, gap {x['gap_before_mV']:+.3f} -> {x['gap_after_mV']:+.3f} mV, bit "
                  f"{x['bit_before']} -> {x['bit_after']} (ref {x.get('bit_ref')}, flipped vs ref {x.get('flipped_vs_ref')})")
    for inst, o in order.items():
        print(f"order independence {inst}: max |A - B| = {o['max_abs_diff_uV']} uV, same bits {o['same_bits']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
