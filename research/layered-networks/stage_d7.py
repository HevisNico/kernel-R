"""Plan v5 fields in the sealed prediction: eligibility, sealed arrival ranges, announced letters, the noise designation.
Pinned by the v5 freeze (FREEZE_PINS.json). stage_d.py, stage_d6.py and the earlier stages are not changed.

  stage_d7.py augment SPEC D_DIR OUT_DIR [inverters=inv/inverter_gate.json]

It runs after stage_d6.py run (D/record.json and D/prediction.json written, the kernel check done) and BEFORE the
seal. It reads D/record.json, D/prediction.json and the inverter gate, adds the fields below, and writes
OUT_DIR/prediction.json canonically (stage_d.canon). D/ is never written: the D step's recorded outputs keep their
sha256 (campaign.Instance.done refuses a changed output), and the seal step seals OUT_DIR. Refusals: a prediction that
already has `v5`, one that is not canonical, an OUT_DIR that already holds a prediction.json.

prediction["v5"]:
- `eligibility`: for XOR3, eligibility_v5.xor3_eligibility (K0, the first-F margin clause on c1_0 and c1_1, with the three
  margins per cell, and bound (a)). For NOT1 and ANDOR3, the kernel's eligible_K0 alone. This is the frozen eligibility.
- `arrival_ranges` (XOR3): the sealed per-port arrival instants after T of the first-layer cells (arrival_bound), with
  GUARD_NS and the pre-network latches.
- `announced` (XOR3, when eligible): per both cell, the letter of each word position. An s position keeps the sealed
  word's s; the clause bears on F reads only, and the s letters remain to be tested in the network. An F position gets
  the frozen variant's call (eligibility_v5.variant) on the cell's minimum F margin, at every combination of the sealed
  instants: one answer is that letter, two answers are an abstention.
  An eligible instance whose F positions do not all get F stops loudly (v5 never announces a silence; at 2.0 us the
  variant subtracts 1 089.45 ns, and the clause keeps at least 1 580 ns, so the margin is there). For an ineligible
  instance `announced` is absent: nothing is asserted.
  `announced.tests` (decision of 2026-11-29): for each test pattern x at which a both cell receives both its
  inputs (spec.rails), the cell's expected letter is the sealed prediction's cell bit at that pattern
  (prediction.cells[code(x)][cell], stage D's composed table at mask (1, 2)). A bit F gets the cell's variant call at
  the sealed schedules, as for the lesson F reads; a bit s stays s. A missing bit stops loudly: no letter is invented.
- `designated_noisy`: true exactly when the frozen eligibility holds (the rule: every K0-eligible instance
  gets N1-N3, whatever N0 gives).
`eligible_K0` keeps the kernel's value, unchanged.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402
import eligibility_v5 as E  # noqa: E402
import spec as specmod  # noqa: E402
import stage_d  # noqa: E402

FORMAT = "layered-v5-prediction-fields/1"


def js(x):
    if isinstance(x, F):
        return str(x)
    if isinstance(x, dict):
        return {str(k): js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [js(v) for v in x]
    return x


def fields(s, rec, pred, gate):
    words = (pred.get("prediction") or {}).get("words") or {}
    bad = sorted(k for k, w in words.items() if not isinstance(w, str) or set(w) - {"s", "F"})
    if bad:                                    # a word is a string over {s, F}; anything else stops the seal loudly
        raise SystemExit(f"STOP: sealed words with a character other than s or F: {bad}")
    if s["tag"] != "XOR3":
        el = bool(pred["eligible_K0"])
        return dict(format=FORMAT, eligibility=dict(eligible=el, rule="eligible_K0 (kernel)"), designated_noisy=el)
    el = E.xor3_eligibility(rec, pred, gate)
    rg = A.first_layer_ranges(s, el["latches"])
    out = dict(format=FORMAT,
               eligibility=dict(eligible=el["eligible"], rule="K0 and min F margin >= 1580 on c1_0, c1_1 and bound (a)",
                                eligible_K0=el["eligible_K0"], anomaly=el["anomaly"], why=el["why"],
                                cells={c: {k: v[k] for k in ("measurable", "first_F_margin_ns", "lesson_min_ns", "min_ns",
                                                             "ok", "anomaly", "why")} for c, v in el["cells"].items()},
                                bound_a=el["bound_a"], threshold_ns=E.THRESHOLD_NS),
               arrival_ranges=dict(guard_ns=str(A.GUARD_NS), latches_ns={n: str(v) for n, v in el["latches"].items()},
                                   cells=rg, direct_ns=int(A.C["direct_ns"])),
               designated_noisy=el["eligible"])
    if el["eligible"]:
        ann = {}
        words = pred["prediction"]["words"]
        for i, c in enumerate(("c1_0", "c1_1")):
            m = el["cells"][c]["min_ns"]
            call = A.announce(rg[c], lambda a: E.variant(m, abs(a[0] - a[1]))[1])
            ann[c] = {g_key: "".join(ch if ch == "s" else ("F" if call == "F" else "?" if call == "abstention" else "s")
                                     for ch in w)
                      for g_key, w in words.items() if g_key.startswith(f"1/{i}/")}
            ann[c]["F_reads_call"] = call
            if call != "F":                    # v5 never announces a silence: eligible implies F at every schedule
                raise SystemExit(f"STOP: {c} is eligible but the variant gives {call!r} at a sealed schedule")
        tests = {}
        for x in specmod.patterns(s["m"]):     # the test slots' two-port reads of the both cells (decision of 15:51Z)
            rails, key = specmod.rails(s, x), str(specmod.code(x))
            for i, c in enumerate(("c1_0", "c1_1")):
                n = s["layers"][0][i]
                if not all(rails[n["source"][a]] for a in range(2)):
                    continue                   # not a two-port read at this pattern
                bit = pred["prediction"]["cells"][key][c]
                if bit is None:
                    raise SystemExit(f"STOP: {c} at test pattern {key}: no sealed bit, the letter cannot be derived")
                tests.setdefault(key, {})[c] = ann[c]["F_reads_call"] if bit else "s"
        out["announced"] = dict(ann, tests=tests)
    return out


def augment(spec_path, d_dir, out_dir, inverters=None):
    s = specmod.load(spec_path)
    d, o = Path(d_dir), Path(out_dir)
    if (o / "prediction.json").exists():
        raise SystemExit(f"refused: {o / 'prediction.json'} exists (written once)")
    b = (d / "prediction.json").read_bytes()
    pred = json.loads(b)
    if stage_d.canon(pred) != b:
        raise SystemExit("refused: D/prediction.json is not canonical")
    if "v5" in pred:
        raise SystemExit("refused: D/prediction.json already has v5 fields")
    cfg = stage_d.sha256_file(HERE / "config.json")      # arrival_bound reads tu, the grid, delta, the direct port there
    if (pred.get("code") or {}).get("config.json") != cfg:
        raise SystemExit(f"refused: the sealed prediction's code.config.json is not the config.json read here ({cfg[:12]})")
    rec = json.loads((d / "record.json").read_text())
    gate = json.loads(Path(inverters).read_text()) if inverters else None
    if s["tag"] == "XOR3" and gate is None:
        raise SystemExit("refused: XOR3 needs inverters=inv/inverter_gate.json")
    pred["v5"] = js(fields(s, rec, pred, gate))
    pred["code"]["stage_d7.py"] = stage_d.sha256_file(HERE / "stage_d7.py")
    for f in ("arrival_bound.py", "eligibility_v5.py"):
        pred["code"][f] = stage_d.sha256_file(HERE / f)
    o.mkdir(parents=True, exist_ok=True)
    (o / "prediction.json").write_bytes(stage_d.canon(pred))
    v = pred["v5"]
    print(json.dumps(dict(eligible=v["eligibility"]["eligible"], designated_noisy=v["designated_noisy"],
                          why=v["eligibility"].get("why", []))))
    return True


def main(argv):
    if len(argv) < 4 or argv[0] != "augment":
        sys.exit(__doc__)
    kw = dict(a.split("=", 1) for a in argv[4:])
    return augment(argv[1], argv[2], argv[3], kw.get("inverters"))


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
