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

The three measures: see `measures` (the decisions of 2026-11-29: all sealed letters count, s included;
coverage over every drawn XOR3 instance; accuracy over issued and verified predictions; lessons AND tests).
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
    """Per two-port read of a first-layer both cell, lessons AND tests (decision of 15:51Z): the announced letter ('F',
    's', '?' for an abstention or no announcement, 'extra' past the end of the sealed word), the observed one, the
    sealed one, and the arrivals after T."""
    import spec as specmod
    ann = (pred.get("v5") or {}).get("announced") or {}
    words = (pred.get("prediction") or {}).get("words") or {}
    cells = (pred.get("prediction") or {}).get("cells") or {}
    rows = []
    for x in rec["lessons"]:
        if x["layer"] != 1:
            continue
        cell = f"c1_{x['cell']}"
        key = f"1/{x['cell']}/{x['group']}"
        sl = rec["slots"][x["slot"]]
        r = next(r for r in sl["reads"] if r["layer"] == 1 and r["index"] == x["cell"])
        if None in r["arrivals"]:
            continue
        a = (ann.get(cell) or {}).get(key)
        letter = a[x["round"]] if a is not None and x["round"] < len(a) else ("?" if a is None else "extra")
        rows.append(dict(kind="lesson", cell=cell, group=x["group"], round=x["round"], slot=x["slot"], announced=letter,
                         observed="F" if r["emission"] is not None else "s",
                         sealed=(words.get(key) or "")[x["round"]:x["round"] + 1] or None,
                         arrivals_rel_ns=[v - sl["T"] for v in r["arrivals"]]))
    for k, sl in enumerate(rec["slots"]):
        if sl["kind"] != "test":
            continue
        code = str(specmod.code(tuple(bool(b) for b in sl["info"]["pattern"])))
        for r in sl["reads"]:
            if r["layer"] != 1 or None in r["arrivals"]:
                continue
            cell = f"c1_{r['index']}"
            a = ((ann.get("tests") or {}).get(code) or {}).get(cell)
            bit = (cells.get(code) or {}).get(cell)
            rows.append(dict(kind="test", cell=cell, pattern=code, slot=k, announced=a or "?",
                             observed="F" if r["emission"] is not None else "s",
                             sealed=None if bit is None else ("F" if bit else "s"),
                             arrivals_rel_ns=[v - sl["T"] for v in r["arrivals"]]))
    return rows


def sealed_letters(pred):
    """The announced letters of the seal, for an instance whose N0 gave no record (issued, not verified)."""
    ann = (pred.get("v5") or {}).get("announced") or {}
    n = [ch for c, d in ann.items() if c != "tests" for k, w in d.items() if k != "F_reads_call" for ch in w]
    n += [l for d in (ann.get("tests") or {}).values() for l in d.values()]
    return [l for l in n if l in ("F", "s")]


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
               designated_noisy=v5.get("designated_noisy"), sealed_letters=sealed_letters(pred), rounds={})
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


def measures(reports):
    """The three measures of PREDICTION_NOTE_2.md, with the decided denominators (2026-11-29, 15:51Z), on N0, over the
    two-port reads of the layer-1 both cells, lessons and tests:
    - coverage = reads that received a prediction (F or s announced) / targeted two-port reads of ALL drawn XOR3
      instances, eligible or not (an ineligible instance announces nothing: all its reads are abstentions);
    - accuracy = correct / predictions issued AND verified (the read observed in N0); issued but unverified (N0 gave no
      record) are reported apart;
    - per-network agreement = networks in which every announced and verified letter is correct / networks with at
      least one prediction; plus the networks entirely in abstention.
    The headline is over ALL sealed letters (s letters count as predictions issued); F only and s only beside it, and
    the eligible-only denominator as an extra, labelled line. A premise-violated instance is IN the measures, with its
    observed times and symbols; it is not in the verdict (analysis_v5)."""
    out = dict(headline=_measures(reports, False, ("F", "s")), F_letters_only=_measures(reports, False, ("F",)),
               s_letters_only=_measures(reports, False, ("s",)),
               extra_eligible_only_denominator=_measures(reports, True, ("F", "s")))
    return out


def _measures(reports, only_eligible, letters):
    rs = [r for r in reports if r["tag"] == "XOR3" and (r["eligible"] or not only_eligible)]
    targeted = issued = correct = verified = 0
    unverified, nets_with_pred, nets_all_right, nets_all_abstain, no_record = 0, 0, 0, 0, []
    for r in rs:
        n0 = r["rounds"]["N0"]
        if "announced" not in n0:                         # N0 gave no record: nothing targeted is known, nothing verified
            if r["eligible"]:
                unverified += sum(1 for l in r.get("sealed_letters") or [] if l in letters)
            no_record.append(r["instance"])
            continue
        rows = n0["announced"]
        if not r["eligible"]:
            rows = [dict(x, announced="?") for x in rows]
        if letters != ("F", "s"):
            rows = [x for x in rows if x["sealed"] in letters]
        pred_rows = [x for x in rows if x["announced"] in letters]
        targeted += len(rows)
        issued += len(pred_rows)
        verified += len(pred_rows)
        correct += sum(x["announced"] == x["observed"] for x in pred_rows)
        if pred_rows:
            nets_with_pred += 1
            nets_all_right += all(x["announced"] == x["observed"] for x in pred_rows)
        elif rows:
            nets_all_abstain += 1
    frac = lambda a, b: dict(num=a, den=b, value=None if b == 0 else a / b)
    return dict(instances=len(rs), coverage=frac(issued, targeted), accuracy=frac(correct, verified),
                issued_not_verified=unverified, instances_without_N0_record=no_record,
                per_network_agreement=frac(nets_all_right, nets_with_pred), networks_entirely_in_abstention=nets_all_abstain)
