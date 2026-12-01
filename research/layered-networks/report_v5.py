"""Plan v5 per-instance report: arrivals against the sealed ranges, then symbols; the noise report; the three measures
of PREDICTION_NOTE_2.md ("Next question — XOR"). Pinned by the v5 freeze (FREEZE_PINS.json). analysis.py calls it (v5); it reads no trace.

Inputs per instance: the SEALED prediction (with prediction["v5"], stage_d7.py), the network records
N<n>/noisy_record.json that exist, and the instance's status.json steps (for the cause of a round that did not finish).

Order, per round: (1) bound (b), arrival dates only (arrival_bound.check_record against the ranges sealed before N0,
GUARD_NS = 50 computed on N0 and applied as is to N1-N3); (2) only then the symbols (arrival_bound.symbols) against the
sealed word, and the announced letters. An arrival out of range stays visible with its observed time and symbol, even
when the symbol is right. The verdict has two official levels, counted apart by analysis_v5: K0 on N0, and K3 on
N1-N3 for the instances with room_K3 (v5_rules.verdict_table_k3, from these rounds' dates and the comparisons). The
noise report below is the per-round account of every designated instance, room or not.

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


FAILURE = "no prediction produced because of a failure"
ABSTAIN = "abstention by the rule"


def targeted_reads(pred, spec_path=None):
    """The TARGETED two-port reads of an XOR3 instance, fixed from the protocol (the plan, the seal and the design),
    independently of any trace received (decision of 2026-11-29). Per both cell c1_0, c1_1:
    - its lesson reads: one per position of its sealed word (prediction.words), or, without a sealed word, of stage D's
      observed word (stage_d_observed_not_a_prediction.words);
    - its test read: the test pattern at which it receives both inputs (spec.rails).
    Each carries the announced letter (F, s) or None with its cause: "abstention by the rule" (an ineligible instance,
    or a variant abstention) or "no prediction produced because of a failure" (no stage D record or no v5 seal).
    Without any stage-D word (stage D failed or never ran), the lesson reads are counted at the design minimum, `hold`
    positions per cell (config.json calendar.hold), flagged by_design_minimum."""
    import spec as specmod
    hold = json.loads((HERE / "config.json").read_text())["calendar"]["hold"]
    s = specmod.load(spec_path or HERE / "specs" / "xor3.json")
    tests = {}
    for x in specmod.patterns(s["m"]):
        rails = specmod.rails(s, x)
        for i, n in enumerate(s["layers"][0]):
            if all(rails[n["source"][a]] for a in range(2)):
                if f"c1_{i}" in tests:            # one test pattern per both cell, by the design; anything else stops
                    raise SystemExit(f"STOP: c1_{i} receives both inputs at two test patterns "
                                     f"({tests[f'c1_{i}']} and {specmod.code(x)}); the targeted reads assume one")
                tests[f"c1_{i}"] = str(specmod.code(x))
    for i in range(len(s["layers"][0])):
        if f"c1_{i}" not in tests:
            raise SystemExit(f"STOP: c1_{i} receives both inputs at no test pattern; the targeted reads assume one")
    v5 = (pred or {}).get("v5") or {}
    ann = v5.get("announced") or {}
    eligible = (v5.get("eligibility") or {}).get("eligible")
    words = ((pred or {}).get("prediction") or {}).get("words") or \
        ((pred or {}).get("stage_d_observed_not_a_prediction") or {}).get("words") or {}
    for i in range(2):                         # one lesson word per both cell (key 1/i/0), by the design
        keys = sorted(k for k in words if k.startswith(f"1/{i}/"))
        if len(keys) > 1:
            raise SystemExit(f"STOP: c1_{i} has {len(keys)} lesson words {keys}; the targeted reads assume one (1/{i}/0)")
    cells = ((pred or {}).get("prediction") or {}).get("cells") or {}
    out = []

    def letter(a):
        if pred is None or not v5:
            return None, FAILURE
        if not eligible:
            return None, ABSTAIN
        if a in ("F", "s"):
            return a, None
        return None, ABSTAIN if a == "?" else FAILURE
    for i, c in enumerate(("c1_0", "c1_1")):
        key = f"1/{i}/0"
        w = words.get(key)
        if w is None:
            for k in range(hold):
                out.append(dict(kind="lesson", cell=c, group=0, round=k, sealed=None, announced=None, cause=FAILURE,
                                by_design_minimum=True))
        else:
            a = (ann.get(c) or {}).get(key)
            for k, ch in enumerate(w):
                l, cause = letter(a[k] if a is not None and k < len(a) else None)
                out.append(dict(kind="lesson", cell=c, group=0, round=k, sealed=ch, announced=l, cause=cause))
        pt = tests[c]
        bit = (cells.get(pt) or {}).get(c)
        l, cause = letter(((ann.get("tests") or {}).get(pt) or {}).get(c))
        out.append(dict(kind="test", cell=c, pattern=pt, sealed=None if bit is None else ("F" if bit else "s"),
                        announced=l, cause=cause))
    return out


def read_key(x):
    return (x["kind"], x["cell"], x.get("group"), x.get("round")) if x["kind"] == "lesson" else (x["kind"], x["cell"], x["pattern"])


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


def partial_dates(pred, rec):
    """The dates of a round that did not finish (an N0 stopped by its own check leaves a partial record): bound (b) on
    every arrival the record holds. One recorded arrival out of its sealed range establishes the violation
    (arrivals_in_range False). Otherwise: True if every planned targeted two-port read has both its arrivals recorded,
    else "not verified". reads_planned (n) and reads_judged (k, the planned reads with both arrivals recorded) give the
    line "k reads judged out of n planned"; the arrivals observed and the planned reads with no recorded arrival are
    listed apart. No letter is read: the letters of a round that did not finish are never verified (the measures count
    them issued, not verified)."""
    rg = ranges_of(pred)
    if rg is None:
        return dict(partial=True)
    b = A.check_record(rec, rg)
    seen = {(x["slot"], x["cell"]) for x in b["rows"]}
    both = {k for k in seen if sum(1 for x in b["rows"] if (x["slot"], x["cell"]) == k) == 2}
    slot_of = {}
    for x in rec.get("lessons") or []:
        if x.get("layer") == 1:
            slot_of[("lesson", f"c1_{x['cell']}", x["group"], x["round"])] = x["slot"]
    missing = []
    planned = targeted_reads(pred) if pred.get("tag") == "XOR3" else []
    for t in planned:
        if t["kind"] != "lesson":
            if not any(x["kind"] == "test" and x["cell"] == t["cell"] for x in b["rows"]):
                missing.append(dict(kind="test", cell=t["cell"], pattern=t.get("pattern")))
            continue
        s = slot_of.get(("lesson", t["cell"], t["group"], t["round"]))
        if s is None or (s, t["cell"]) not in both:
            missing.append(dict(kind="lesson", cell=t["cell"], group=t["group"], round=t["round"], slot=s))
    n, k = len(planned), len(planned) - len(missing)
    verdict = False if b["premise_violated"] else True if n and k == n else NOT_VERIFIED
    return dict(partial=True, arrivals_in_range=verdict, arrivals=b["arrivals"], reads_planned=n, reads_judged=k,
                reads_line=f"{k} reads judged out of {n} planned",
                outside=[dict(slot=o["slot"], cell=o["cell"], port=o["port"], observed_rel_ns=o["observed_rel_ns"],
                              sealed_ns=o["sealed_ns"]) for o in b["outside"]],
                arrivals_observed=[dict(slot=x["slot"], cell=x["cell"], port=x["port"], observed_rel_ns=x["observed_rel_ns"],
                                        in_range=x["in_range"]) for x in b["rows"]],
                reads_without_arrivals=missing)


def instance_report(name, pred, folder, status=None):
    folder = Path(folder)
    steps = (status or {}).get("steps", {})
    v5 = pred.get("v5") or {}
    out = dict(instance=name, tag=pred["tag"], seed=pred["seed"], eligible=(v5.get("eligibility") or {}).get("eligible"),
               designated_noisy=v5.get("designated_noisy"), sealed_letters=sealed_letters(pred),
               targeted=targeted_reads(pred) if pred["tag"] == "XOR3" else [], rounds={})
    for n in ROUNDS:
        f = folder / f"N{n}" / "noisy_record.json"
        st = steps.get(f"N{n}") or {}
        cst = steps.get(f"C{n}") or {}
        row = dict(designated=n == 0 or bool(v5.get("designated_noisy")),
                   finished=f.exists() and st.get("status", "done") == "done",
                   compared=(folder / f"N{n}" / "comparison.json").exists() and cst.get("status", "done") == "done")
        if not row["finished"]:
            row["cause"] = st.get("why") or (st.get("status") and f"status {st['status']}") or "not started"
        if f.exists() and row["finished"]:               # dates, then letters
            row.update(round_report(pred, json.loads(f.read_text())))
        elif f.exists():                                 # a partial record: its dates are judged, no letter is read
            row.update(partial_dates(pred, json.loads(f.read_text())))
        out["rounds"][f"N{n}"] = row
    n0 = out["rounds"]["N0"]
    for n in ROUNDS[1:]:                                   # N0 alongside, at the same cell and slot
        r = out["rounds"][f"N{n}"]
        if "announced" in r and "announced" in n0:
            at0 = {(x["cell"], x["slot"]): x["observed"] for x in n0["announced"]}
            for x in r["announced"]:
                x["N0_observed"] = at0.get((x["cell"], x["slot"]))
    return out


NOT_VERIFIED = "not verified"


def arrivals_verdict(values):
    """True only when every value is True (every arrival observed and in its sealed range); False as soon as one is
    False; otherwise NOT_VERIFIED: a missing time (no observation) is never "in range"."""
    v = list(values)
    if any(x is False for x in v):
        return False
    return True if v and all(x is True for x in v) else NOT_VERIFIED


NO_SEALED_RANGES = ("NOT1", "ANDOR3")       # the groups whose predictions seal no arrival ranges
NOT_APPLICABLE = "not applicable (no sealed ranges)"


def has_ranges(r):
    return (r.get("tag") or "").split("_")[0] not in NO_SEALED_RANGES


def _round_counts(rs, k):
    ar = [r for r in rs if has_ranges(r)]
    return dict(designated=len(rs), finished=sum(r["rounds"][k]["finished"] for r in rs),
                compared=sum(r["rounds"][k]["compared"] for r in rs),
                arrivals_in_range=sum(r["rounds"][k].get("arrivals_in_range") is True for r in ar),
                arrivals_outside=sum(r["rounds"][k].get("arrivals_in_range") is False for r in ar),
                arrivals_not_verified=sum(r["rounds"][k].get("arrivals_in_range") not in (True, False) for r in ar),
                arrivals_not_applicable=len(rs) - len(ar),
                symbols_agree=sum(r["rounds"][k]["finished"] and not r["rounds"][k].get("symbol_mismatches") for r in rs))


def noise_counts(reports):
    """DESIGNATED / FINISHED / COMPARED per noisy round, per group and per distinct seed. The arrival dates are judged
    only where ranges are sealed: a NOT1 or ANDOR3 instance is counted apart, "not applicable (no sealed ranges)",
    never "not verified" (which is kept for an XOR3 round whose arrivals were not all observed in range: every value
    that is neither True nor False, a round with no record and a partial record with every recorded arrival in range
    alike, so that the three arrival counters always sum to the XOR3 rounds designated)."""
    out = {}
    rs = [r for r in reports if r["designated_noisy"]]
    for n in ROUNDS[1:]:
        k = f"N{n}"
        out[k] = dict(_round_counts(rs, k),
                      per_group={g: _round_counts([r for r in rs if (r.get("tag") or "").split("_")[0] == g], k)
                                 for g in sorted({(r.get("tag") or "").split("_")[0] for r in rs if r.get("tag")})},
                      not_finished=[dict(instance=r["instance"], cause=r["rounds"][k].get("cause")) for r in rs
                                    if not r["rounds"][k]["finished"]])
    seeds = sorted({r["seed"] for r in rs})

    def in_range(s, k):
        of = [r for r in reports if r["seed"] == s]
        if of and not any(has_ranges(r) for r in of):
            return NOT_APPLICABLE
        return arrivals_verdict(r["rounds"][k].get("arrivals_in_range") for r in of if has_ranges(r))
    out["per_seed"] = {str(s): {f"N{n}": dict(finished=any(r["rounds"][f"N{n}"]["finished"] for r in reports if r["seed"] == s),
                                              in_range=in_range(s, f"N{n}"))
                                for n in ROUNDS[1:]} for s in seeds}
    out["distinct_seeds"] = len(seeds)
    return out


def measures(reports):
    """The three measures of PREDICTION_NOTE_2.md, with the decisions of 2026-11-29 (15:51Z and 15:52Z), on N0,
    over the TARGETED two-port reads of the layer-1 both cells, lessons and tests (`targeted_reads`, fixed from the
    protocol: a machine that goes down keeps its planned reads in the denominator):
    - coverage = targeted reads that received a prediction (F or s announced) / targeted reads of ALL drawn XOR3
      instances; the detail keeps "abstention by the rule" and "no prediction produced because of a failure" apart;
    - accuracy = correct / predictions issued AND verified (the read observed in N0); issued but not verified apart;
    - per-network agreement, over ONE denominator, the networks that received at least one prediction:
      AGREEING (every issued letter verified and correct), DISAGREEING (at least one verified letter wrong),
      INCOMPLETELY VERIFIED (every verified letter correct, at least one issued letter unverified); plus, apart, the
      networks entirely in abstention by the rule and the networks with no prediction because of a failure (lost
      before their seal), never counted together.
    The headline is over ALL sealed letters (s letters count as predictions issued); F only and s only beside it, and
    the eligible-only denominator as an extra, labelled line. A premise-violated instance is IN the measures, with its
    observed times and symbols; it is not in the verdict (analysis_v5). Reads observed past the end of a sealed word are
    not targeted: they are listed apart (extra_reads)."""
    return dict(headline=_measures(reports, False, ("F", "s")), F_letters_only=_measures(reports, False, ("F",)),
                s_letters_only=_measures(reports, False, ("s",)),
                extra_eligible_only_denominator=_measures(reports, True, ("F", "s")))


def _measures(reports, only_eligible, letters):
    rs = [r for r in reports if r["tag"] == "XOR3" and (r["eligible"] or not only_eligible)]
    tot = dict(targeted=0, issued=0, verified=0, correct=0, issued_not_verified=0, abstention_by_the_rule=0,
               no_prediction_failure=0)
    nets = dict(agreeing=[], disagreeing=[], incompletely_verified=[], entirely_in_abstention=[],
                no_prediction_because_of_a_failure=[])
    extra = []
    for r in rs:
        tg = r.get("targeted") or []
        if letters != ("F", "s"):
            tg = [t for t in tg if t["sealed"] in letters]
        obs = {read_key(x): x for x in (r["rounds"]["N0"].get("announced") or [])}
        extra += [dict(instance=r["instance"], read=x) for x in (r["rounds"]["N0"].get("announced") or [])
                  if x["kind"] == "lesson" and x["announced"] == "extra"]
        iss = [t for t in tg if t["announced"] in letters]
        ver = [(t, obs[read_key(t)]) for t in iss if read_key(t) in obs]
        tot["targeted"] += len(tg)
        tot["issued"] += len(iss)
        tot["verified"] += len(ver)
        tot["correct"] += sum(t["announced"] == o["observed"] for t, o in ver)
        tot["issued_not_verified"] += len(iss) - len(ver)
        tot["abstention_by_the_rule"] += sum(t["announced"] is None and t["cause"] == ABSTAIN for t in tg)
        tot["no_prediction_failure"] += sum(t["announced"] is None and t["cause"] == FAILURE for t in tg)
        if not iss:
            if tg and any(t["cause"] == FAILURE for t in tg):    # lost before its seal: a failure, not an abstention
                nets["no_prediction_because_of_a_failure"].append(r["instance"])
            elif tg:
                nets["entirely_in_abstention"].append(r["instance"])
        elif any(t["announced"] != o["observed"] for t, o in ver):
            nets["disagreeing"].append(r["instance"])
        elif len(ver) < len(iss):
            nets["incompletely_verified"].append(r["instance"])
        else:
            nets["agreeing"].append(r["instance"])
    frac = lambda a, b: dict(num=a, den=b, value=None if b == 0 else a / b)
    with_pred = len(nets["agreeing"]) + len(nets["disagreeing"]) + len(nets["incompletely_verified"])
    return dict(instances=len(rs), coverage=frac(tot["issued"], tot["targeted"]),
                coverage_detail=dict(abstention_by_the_rule=tot["abstention_by_the_rule"],
                                     no_prediction_produced_because_of_a_failure=tot["no_prediction_failure"]),
                accuracy=frac(tot["correct"], tot["verified"]), issued_not_verified=tot["issued_not_verified"],
                per_network=dict(denominator_networks_with_a_prediction=with_pred,
                                 agreeing=frac(len(nets["agreeing"]), with_pred),
                                 disagreeing=frac(len(nets["disagreeing"]), with_pred),
                                 incompletely_verified=frac(len(nets["incompletely_verified"]), with_pred),
                                 lists=nets),
                networks_entirely_in_abstention=len(nets["entirely_in_abstention"]),
                networks_with_no_prediction_because_of_a_failure=len(nets["no_prediction_because_of_a_failure"]),
                extra_reads=extra)


def failed_instance_report(name, tag, seed):
    """An instance with no sealed prediction (stage D failed or never ran, the machine went down): its targeted reads
    stay in the coverage denominator, at the design minimum, with the cause "no prediction produced because of a
    failure"."""
    return dict(instance=name, tag=tag, seed=seed, eligible=None, designated_noisy=None, sealed_letters=[],
                targeted=targeted_reads(None) if tag == "XOR3" else [],
                rounds={f"N{n}": dict(designated=n == 0, finished=False, compared=False, cause=FAILURE) for n in ROUNDS})
