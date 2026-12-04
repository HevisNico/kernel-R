"""Coordinator side: every number the extension's report quotes, in one file. Development only.

  python3 -I summarize_ext.py DEST RESULTS.json OUT.json

DEST is the ingest folder (ingest.py pull), RESULTS.json compare_ext.py's output over JOBS.json. The phase-3 records
under DEST are read with compare_adv.py's analysis. Nothing here judges anything new: it counts what compare_ext.py
and compare_adv.py already decided, and classifies the step-D failures from their records.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_adv  # noqa: E402

MARGIN = 0.5
PILOT = "W00"                  # the pilot's test archive (tooling check, not counted) is never read, as in compare_ext


def records(dest, pattern):
    return [f for f in sorted(Path(dest).glob(pattern)) if f.relative_to(dest).parts[0] != PILOT]


def phase1(rows):
    clean = [r for r in rows if r.get("round") == 0 and "cells" in r]
    noisy = [r for r in rows if r.get("round", 0) > 0 and "cells" in r]
    sign_changes, big, big_changed, flips_pred, flips_seen = [], 0, 0, 0, 0
    word_units, word_changed = 0, 0
    for r in noisy:
        for c, x in r["cells"].items():
            if abs(x["predicted_mV"]) > MARGIN:
                big += 1
                big_changed += x["sign"] != x["sign_predicted"]
            if x["sign"] != x["sign_predicted"]:
                sign_changes.append(abs(x["predicted_mV"]))
            for g, wp in x["words_predicted"].items():
                word_units += 1
                word_changed += x["words"].get(g) != wp
    for r in clean:
        for c, x in r["cells"].items():
            if x.get("flip_predicted"):
                flips_pred += 1
                flips_seen += x["sign"] == x["sign_predicted"]
    judged_noisy = [r for r in noisy if r.get("held") is not None]
    return dict(
        runs=len(rows), received=len(clean) + len(noisy),
        noiseless=dict(runs=len(clean), held=sum(r["held"] is True for r in clean),
                       mismatch_ok=sum(r["mismatch_ok"] for r in clean),
                       predicted_flips=flips_pred, predicted_flips_seen=flips_seen),
        noisy=dict(runs=len(noisy), judged=len(judged_noisy), judged_held=sum(r["held"] is True for r in judged_noisy),
                   mismatch_ok=sum(r["mismatch_ok"] for r in noisy),
                   sign_changes=len(sign_changes), sign_changes_max_abs_predicted_mV=round(max(sign_changes), 4)
                   if sign_changes else None,
                   cells_beyond_margin=big, cells_beyond_margin_changed=big_changed,
                   trained_units=word_units, trained_units_word_changed=word_changed))


def classify_failure(dest, gid):
    for steps in records(dest, f"W*/{gid}/chain/steps.json"):
        s = json.loads(steps.read_text())
        for name in ("deck", "inverters", "D", "v5", "seal"):
            if s.get(name, {}).get("status") == "failed":
                if name != "D":
                    return f"{name} step"
                rec = steps.parent / "D" / "record.json"
                st = json.loads(rec.read_text()).get("status", "") if rec.exists() else ""
                low = st.lower()
                m = re.match(r"failed: fatal simulator message during: (\S+)", st)
                if m and m.group(1) != "tran":
                    return "simulator abort mid-run (timestep too small)"
                if "timestep too small" in low:
                    return "simulator abort at the first time point (timestep too small)"
                if m:
                    return "recovered 'singular matrix' warning at the start"
                if re.match(r"failed: xc\d_\d\.p", st):
                    return "latch fired at the start (10 us transient-op fallback)"
                return "other: " + st[:60]
    return "failed (no record)"


def phase2(groups, dest, p1):
    out = dict(groups=len(groups), chains=Counter(), failure_classes=Counter(), runs=Counter(),
               word_mispredictions=Counter(), sign_refutations=[], stability=defaultdict(Counter),
               distinct_cells_compared=0, chains_by_condition=defaultdict(Counter))
    cells = set()
    for g in groups:
        chain = g["jobs"].get(g["group"] + "_chain", "not received")
        state = {"done": "done", "failed": "failed"}.get(chain, "not run (stopped by decision or never reached)")
        out["chains"][state] += 1
        if chain == "failed":
            out["failure_classes"][classify_failure(dest, g["group"])] += 1
        cond = f"{g['temp']}_{g['corner']}"
        out["chains_by_condition"][cond][state] += 1
        for v, run in g.get("runs", {}).items():
            out["runs"]["held" if run["held"] else "refuted"] += 1
            for c, x in run["cells"].items():
                if x["verdict"] == "REFUTED" and x["sign"] != x["sign_predicted"]:
                    out["sign_refutations"].append(dict(group=g["group"], variant=v, cell=c, gap_mV=x["gap_mV"],
                                                        predicted_mV=x["predicted_mV"]))
                for grp, wp in x["words_predicted"].items():
                    wo = x["words"].get(grp)
                    if wo is None or wo == wp:
                        continue
                    d = wo.count("s") - wp.count("s")
                    out["word_mispredictions"]["one more write" if d == 1 else "one fewer write" if d == -1
                                               else "other"] += 1
        ref = g.get("runs", {}).get("ref")
        if ref:
            p27 = p1[g["instance"]]["variants"]["ref"]
            for c, x in ref["cells"].items():
                g27 = p27[c]["final_gap_mV"]
                cells.add((g["instance"], c))
                k = ("within margin" if abs(g27) <= MARGIN or abs(x["gap_mV"]) <= MARGIN else
                     "same" if (x["gap_mV"] > 0) == (g27 > 0) else "flipped")
                out["stability"][cond][k] += 1
    out["distinct_cells_compared"] = len(cells)
    out["stability_total"] = dict(sum((Counter(v) for v in out["stability"].values()), Counter()))
    for k in ("chains", "failure_classes", "runs", "word_mispredictions"):
        out[k] = dict(out[k])
    for k in ("stability", "chains_by_condition"):
        out[k] = {c: dict(v) for c, v in sorted(out[k].items(), key=lambda kv: (int(kv[0].split("_")[0]), kv[0]))}
    return out


def phase3(dest, p1):
    """compare_adv.analyse on every phase-3 record, each cell's bit against the instance's ref prediction, the
    order-independence check between adv_off_a and adv_off_b, and the counts the report quotes."""
    recs = records(dest, "W*/P3_*/noisy_record.json")
    runs = []
    for f in recs:
        a = compare_adv.analyse(json.loads(f.read_text()))
        a["job"] = f.parent.name
        ref = p1[a["instance"]]["variants"]["ref"]
        for c, x in a["cells"].items():
            x["bit_ref"] = ref[c]["sign"]
            x["flipped_vs_ref"] = x["bit_after"] != ref[c]["sign"]
        runs.append(a)
    pairs = defaultdict(dict)
    for r in runs:
        pairs[r["instance"]][r["adversary"]] = r
    order = {}
    for inst, d in sorted(pairs.items()):
        if len(d) == 2:
            a, b = d["adv_off_a"]["end_u"], d["adv_off_b"]["end_u"]
            order[inst] = dict(max_abs_diff_uV=round(max(abs(x - y) for c in a for x, y in zip(a[c], b[c])) * 1e6, 3),
                               same_bits=all(d["adv_off_a"]["cells"][c]["bit_after"] ==
                                             d["adv_off_b"]["cells"][c]["bit_after"] for c in a))
    moved = []
    for r in runs:
        for c, x in r["cells"].items():
            if x["writes"]["1"] != x["writes"]["2"]:
                moved.append(dict(job=r["job"], cell=c, writes=x["writes"], gap_before_mV=x["gap_before_mV"],
                                  gap_after_mV=x["gap_after_mV"],
                                  toward_zero=abs(x["gap_after_mV"]) < abs(x["gap_before_mV"]),
                                  ends_within_margin=abs(x["gap_after_mV"]) <= MARGIN))
    cells_written = Counter(c for r in runs for c, x in r["cells"].items() if x["writes"]["1"] or x["writes"]["2"])
    summary = dict(
        runs=len(runs), by_variant=dict(Counter(r["adversary"] for r in runs)),
        instances=len(pairs), function_kept=sum(r["function_kept"] for r in runs),
        tests_all_fire=sum(r["tests"] == ["FIRE"] * 4 for r in runs),
        upward_changes=sum(r["upward_changes"] for r in runs),
        bits_changed_by_adversary=sum(x["bit_after"] != x["bit_before"] for r in runs for x in r["cells"].values()),
        bits_flipped_vs_ref=sum(x["flipped_vs_ref"] for r in runs for x in r["cells"].values()),
        cells_written=dict(cells_written),
        max_abs_change_unwritten_cells_mV=round(max([abs(x["gap_after_mV"] - x["gap_before_mV"]) for r in runs
                                                     for x in r["cells"].values()
                                                     if not (x["writes"]["1"] or x["writes"]["2"])] or [0]), 4),
        writes_per_port=dict(Counter(n for r in runs for x in r["cells"].values() for n in x["writes"].values()
                                     if n)),
        unequal_write_counts=moved,
        order_pairs=len(order), order_max_abs_diff_uV=max([o["max_abs_diff_uV"] for o in order.values()] or [None]),
        order_same_bits=sum(o["same_bits"] for o in order.values()))
    return dict(summary=summary, order_independence=order,
                runs=[{k: v for k, v in r.items() if k != "end_u"} for r in runs])


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    dest, res, outp = Path(argv[0]), json.loads(Path(argv[1]).read_text()), Path(argv[2])
    p1 = {p["instance"]: p for p in json.loads((HERE / "PREDICTIONS_P1.json").read_text())["instances"]}
    out = dict(phase1=phase1(res["phase1"]), phase2=phase2(res["phase2"], dest, p1), phase3=phase3(dest, p1))
    outp.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(dict(phase1=out["phase1"], phase2={k: v for k, v in out["phase2"].items()
                                                         if k not in ("stability", "sign_refutations",
                                                                      "chains_by_condition")},
                          phase3={k: v for k, v in out["phase3"]["summary"].items() if k != "unequal_write_counts"}),
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
