"""Plan v5 per-instance report: arrivals against the sealed ranges, then symbols; the noise report; the three measures
of PREDICTION_NOTE_2.md ("Next question — XOR"). Development only. analysis.py calls it (v5); it reads no trace.

Inputs per instance: the SEALED prediction (with prediction["v5"], stage_d7.py), the network records
N<n>/noisy_record.json that exist, and the instance's status.json steps (for the cause of a round that did not finish).

Order, per round: (1) bound (b), arrival dates only (arrival_bound.check_record against the ranges sealed before N0,
GUARD_NS = 50 computed on N0 and applied as is to N1-N3); (2) only then the symbols (arrival_bound.symbols) against the
sealed word, and the announced letters. An arrival out of range stays visible with its observed time and symbol, even
when the symbol is right. K0 (N0) is the only verdict; the noise report is exploratory.

The noise report: per designated instance, rounds N1-N3, each "finished" (record present, status done), "compared"
(comparison present) or not, with its cause; per round and per distinct seed: arrivals in range and symbol agreement,
with N0 alongside at the same cell and slot. Counts DESIGNATED / FINISHED / COMPARED.

The three measures (on N0, XOR3, the first-layer both cells' lesson reads, the sealed word positions):
- coverage = reads with a prediction (F or s announced, not an abstention) / targeted two-port reads;
- accuracy = correct predictions / predictions issued;
- per-network agreement = networks in which every announced symbol was checked and is correct / networks with at
  least one prediction; plus the number of networks entirely in abstention.
Test-slot reads enter the timing column only, never the measures (decision of 2026-11-29).
The denominators (which instances' reads are "targeted") are the plan's to fix before the draw; `measures` takes the
instance list and reports both choices: the eligible instances only, and every XOR3 instance (an ineligible one
announces nothing, so all its targeted reads are abstentions).
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402

ROUNDS = (0, 1, 2, 3)


def ranges_of(pred):
    rg = (pred.get("v5") or {}).get("arrival_ranges")
    return None if rg is None else rg["cells"]


def announced_rows(pred, rec):
    """Per lesson read of a first-layer both cell: the announced letter ('F', 's' or '?') and the observed one."""
    ann = (pred.get("v5") or {}).get("announced") or {}
    words = (pred.get("prediction") or {}).get("words") or {}
    rows = []
    for x in rec["lessons"]:
        if x["layer"] != 1:
            continue
        cell = f"c1_{x['cell']}"
        key = f"1/{x['cell']}/{x['group']}"
        sl = rec["slots"][x["slot"]]
        r = next(r for r in sl["reads"] if r["layer"] == 1 and r["index"] == x["cell"])
        if None in r["arrivals"]:
            continue                                     # not a two-port read
        a = (ann.get(cell) or {}).get(key)
        letter = a[x["round"]] if a is not None and x["round"] < len(a) else ("?" if a is None else "extra")
        obs = "F" if r["emission"] is not None else "s"
        rows.append(dict(cell=cell, group=x["group"], round=x["round"], slot=x["slot"], announced=letter,
                         observed=obs, sealed=(words.get(key) or "")[x["round"]:x["round"] + 1] or None))
    return rows


def round_report(pred, rec):
    rg = ranges_of(pred)
    b = A.check_record(rec, rg) if rg is not None else None                 # (1) dates first
    sy = A.symbols(rec, (pred.get("prediction") or {}).get("words") or {})  # (2) then symbols
    return dict(arrivals_in_range=None if b is None else not b["premise_violated"],
                arrivals=None if b is None else b["arrivals"],
                outside=[] if b is None else [dict(slot=o["slot"], cell=o["cell"], port=o["port"],
                                                    observed_rel_ns=o["observed_rel_ns"], sealed_ns=o["sealed_ns"])
                                               for o in b["outside"]],
                symbols_compared=sum(1 for x in sy if x["matches"] is not None),
                symbol_mismatches=[x for x in sy if x["matches"] is False],
                announced=announced_rows(pred, rec))


def instance_report(name, pred, folder, status=None):
    folder = Path(folder)
    steps = (status or {}).get("steps", {})
    v5 = pred.get("v5") or {}
    out = dict(instance=name, tag=pred["tag"], seed=pred["seed"], eligible=(v5.get("eligibility") or {}).get("eligible"),
               designated_noisy=v5.get("designated_noisy"), rounds={})
    for n in ROUNDS:
        f = folder / f"N{n}" / "noisy_record.json"
        st = steps.get(f"N{n}") or {}
        cst = steps.get(f"C{n}") or {}
        row = dict(designated=n == 0 or bool(v5.get("designated_noisy")),
                   finished=f.exists() and st.get("status", "done") == "done",
                   compared=(folder / f"N{n}" / "comparison.json").exists() and cst.get("status", "done") == "done")
        if not row["finished"]:
            row["cause"] = st.get("why") or (st.get("status") and f"status {st['status']}") or "not started"
        if f.exists():
            row.update(round_report(pred, json.loads(f.read_text())))
        out["rounds"][f"N{n}"] = row
    n0 = out["rounds"]["N0"]
    for n in ROUNDS[1:]:                                   # N0 alongside, at the same cell and slot
        r = out["rounds"][f"N{n}"]
        if "announced" in r and "announced" in n0:
            at0 = {(x["cell"], x["slot"]): x["observed"] for x in n0["announced"]}
            for x in r["announced"]:
                x["N0_observed"] = at0.get((x["cell"], x["slot"]))
    return out


def noise_counts(reports):
    """DESIGNATED / FINISHED / COMPARED per noisy round, and per distinct seed."""
    out = {}
    for n in ROUNDS[1:]:
        rs = [r for r in reports if r["designated_noisy"]]
        k = f"N{n}"
        out[k] = dict(designated=len(rs), finished=sum(r["rounds"][k]["finished"] for r in rs),
                      compared=sum(r["rounds"][k]["compared"] for r in rs),
                      arrivals_in_range=sum(r["rounds"][k].get("arrivals_in_range") is True for r in rs),
                      symbols_agree=sum(r["rounds"][k]["finished"] and not r["rounds"][k].get("symbol_mismatches")
                                        for r in rs),
                      not_finished=[dict(instance=r["instance"], cause=r["rounds"][k].get("cause")) for r in rs
                                    if not r["rounds"][k]["finished"]])
    seeds = sorted({r["seed"] for r in reports if r["designated_noisy"]})
    out["per_seed"] = {str(s): {f"N{n}": dict(finished=any(r["rounds"][f"N{n}"]["finished"] for r in reports if r["seed"] == s),
                                              in_range=all(r["rounds"][f"N{n}"].get("arrivals_in_range") is not False
                                                           for r in reports if r["seed"] == s))
                                for n in ROUNDS[1:]} for s in seeds}
    out["distinct_seeds"] = len(seeds)
    return out


def measures(reports, only_eligible):
    """The three measures for all announced letters together, and separately for the F letters (the variant's calls)
    and the s letters (copied from the sealed word), until the plan fixes which count (decision of 2026-11-29)."""
    out = _measures(reports, only_eligible, ("F", "s"))
    out["F_letters_only"] = _measures(reports, only_eligible, ("F",))
    out["s_letters_only"] = _measures(reports, only_eligible, ("s",))
    return out


def _measures(reports, only_eligible, letters):
    rs = [r for r in reports if r["tag"] == "XOR3" and (r["eligible"] or not only_eligible)]
    targeted = issued = correct = 0
    nets_with_pred = nets_all_right = nets_all_abstain = 0
    for r in rs:
        rows = r["rounds"]["N0"].get("announced") or []
        if not r["eligible"]:
            rows = [dict(x, announced="?") for x in rows]
        if letters != ("F", "s"):                       # a letter class: its targeted reads are the sealed positions of it
            rows = [x for x in rows if x["sealed"] in letters]
        pred_rows = [x for x in rows if x["announced"] in letters]
        targeted += len(rows)
        issued += len(pred_rows)
        correct += sum(x["announced"] == x["observed"] for x in pred_rows)
        if pred_rows:
            nets_with_pred += 1
            nets_all_right += all(x["announced"] == x["observed"] for x in pred_rows)
        elif rows:
            nets_all_abstain += 1
    frac = lambda a, b: dict(num=a, den=b, value=None if b == 0 else a / b)
    return dict(instances=len(rs), coverage=frac(issued, targeted), accuracy=frac(correct, issued),
                per_network_agreement=frac(nets_all_right, nets_with_pred), networks_entirely_in_abstention=nets_all_abstain)
