"""XOR step 3: opening the tables (PLAN_STEP3.md, approved, public at 5edd3367). Development only.
Written before any step-3 calibration record or replay result was read; tested on synthetic inputs only.

  analyze_step3.py PREDICTION_STEP3.json OUT.json REPLAY_JSON [REPLAY_JSON ...]

Each REPLAY_JSON is a grid_replay3.py output (replay.json). A replay is used only if status == "done" and
deck_identical is true; others are listed as rejected. A reading is matched by (seed, cell, dates p1/p2 in integer
ns); the dates are checked, in integer ns, against the slot-2 arrivals. Two usable replays of the same reading must agree on symbol
and latch, else the script stops. Observed symbol: F if the slot-2 read has an emission, else s. Signed margin (ns) =
(earlier arrival + 20 us) - latch; undefined for s.

1. CONTROL (PLAN §4), zero separation, reported first. For a cell with a prediction: pass if the symbol is F and the
   latch delay from the first arrival equals the calibration's (20 us - m_cal) to within 0.1 us. A failing or missing
   control keeps the cell visible and FLAGS its scores (flagged_cells). For a cell without a prediction, the observed
   symbol is reported only.
2. MAIN TALLY (PLAN §5), per predictor (always_F, original, variant), in the primary and the secondary analysis, over the
   960 targeted non-zero readings: "no prediction", "abstention" and "issued, not verified" kept apart; coverage over all
   targeted readings, then over the analysable population; headline first: s calls right / s calls verified, the
   distinct cells carrying s calls, the abstentions; then coverage and F correctness; then the cells with at least one
   error among the cells that received a call, and the seeds affected. Also per range (main 0.8-1.6 us at mean 12.0;
   widened 2.4-9.6 us) and per separation.
3. COMPLEMENT (PLAN §10), reported separately, the same tally; also split by network order and by the one schedule
   observed in the network (c1_1, p2 ahead).
4. DESCRIPTIVE, never scored: the switch point per cell and order (last F and first s if monotone, else the whole
   sequence); late latches (every observed F with a negative signed margin: cell, separation, order); the observed
   symbols of the "no prediction" cells.
Owner decisions of 2026-11-29T09:16:18Z (before any replay):
5. MARKED CELLS. A cell whose prediction entries carry "flag" (43683 c1_1, need1_third_read_is_second_F) stays in both
   analyses; every tally of 2 and 3 (and the late-latch count) is given twice: "reference_all_cells" (the reference)
   and "informative_without_marked_cells" (information only).
6. OWNER TABLE (OWNER_CRITERION_STEP3.md), frozen variant, primary (34 cells) and K0 secondary (26 cells), per range
   0.8 / 1.6 / 2.0 complement / widened 2.4-9.6: the cells that received an F call, an s call, abstentions only, at
   least one error (F called and s observed, or s called and F observed; an abstention or no call is not an error; each
   port order counts; latch delay does not enter); then the criterion's inputs evaluated mechanically. The reference is
   all cells; informative variants: without 43683 c1_1, without 43683 c1_1 and 86904 c1_1, without the cells whose
   zero control FAILED (control result "FAIL" only: a cell whose control reading is MISSING stays flagged under §4 but
   is NOT excluded from this variant). A call issued but not verified is neither right nor wrong, and the "no error" input is null
   while any zone call is unverified (an unverified call outside the zone does not touch it). Description only: the
   script decides nothing.
   READING RULE (the two auditors): "reference_all_cells" is the REFERENCE tally. Every "informative_without_..." variant
   is information only and can neither rescue nor create a failure.
   Table legend: a cell counts under each kind of call it received in the range. At 0.8, 1.6 and 2.0 the two orders
   share one predicted margin (the mean does not enter), so no cell can count under both F and s there (asserted on the
   sealed file); in the widened range one cell can count under both.
   NEAR THRESHOLD: in the zone, every variant call within 100 ns of its threshold (F with margin < 50 + 100 ns, s with
   margin > -150 - 100 ns) is listed with its predicted margin, observed symbol and observed margin, whatever the outcome.
   MATCHING without float comparison: a reading is matched to a replay on the integer key (seed, cell, p1 ns, p2 ns),
   p_ns = round(1000 * date_us), from the sealed reading's "dates_p1_p2_us" and the replay's "times_us" (itself checked
   against the slot-2 arrivals, integer ns); ranges use the sealed "part" and "range" fields and the separation as an
   integer in tenths of a microsecond, round(10 * "sep_us") of the sealed reading.
   UNMATCHED: every usable replay observation whose integer key matches no sealed reading (control, main or complement)
   is counted and listed (unmatched_replay_observations); it is never scored.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

TU_NS = 20000
CTRL_TOL_NS = 100
PRED = ("always_F", "original", "variant")
OWNER_EXCLUDE = ((43683, "c1_1"), (86904, "c1_1"))


def canon(o):
    return (json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key(seed, cell, d):
    return (seed, cell, round(d[0] * 1000), round(d[1] * 1000))


def tenths(x):
    return round(x["sep_us"] * 10)


def callof(r, p):
    if "decision" in r:
        return "no prediction"
    return "F" if p == "always_F" else r[p]["call"]


def main():
    pred_p, out_p = Path(sys.argv[1]), Path(sys.argv[2])
    P = json.loads(pred_p.read_text())
    assert P["format"] == "xor-step3-prediction/1"
    obs, used, rejected = {}, [], []
    for p in map(Path, sys.argv[3:]):
        rj = json.loads(p.read_text())
        if not (rj.get("status") == "done" and rj.get("deck_identical") is True):
            rejected.append(dict(file=str(p), status=rj.get("status"), deck_identical=rj.get("deck_identical")))
            continue
        seed = int(rj["instance"].split("_")[1])
        used.append(dict(file=str(p), sha256=sha(p), seed=seed, case=rj.get("case")))
        s2 = rj["slots"][2]
        for c, d in rj["times_us"].items():
            r = [x for x in s2["reads"] if f"c{x['layer']}_{x['index']}" == c][0]
            arr = [a - s2["T"] for a in r["arrivals"]]
            assert arr == [round(x * 1000) for x in d], (p, c, arr, d)
            sym = "F" if r["emission"] is not None else "s"
            lat = None if r["latch"] is None else r["latch"] - s2["T"]
            first = round(min(d) * 1000)
            o = dict(symbol=sym, latch_from_T_ns=lat, signed_margin_ns=None if lat is None else first + TU_NS - lat,
                     delay_from_first_arrival_ns=None if lat is None else lat - first, file=str(p))
            k = key(seed, c, d)
            if k in obs and (obs[k]["symbol"], obs[k]["latch_from_T_ns"]) != (sym, lat):
                sys.exit(f"ERROR: two replays of {k} disagree")
            obs[k] = o

    def attach(r):
        x = dict(r)
        o = obs.get(key(r["seed"], r["cell"], r["dates_p1_p2_us"]))
        x["execution"] = "reading done" if o else "missing"
        if o:
            x.update(observed_symbol=o["symbol"], signed_margin_ns=o["signed_margin_ns"],
                     delay_from_first_arrival_ns=o["delay_from_first_arrival_ns"], replay_file=o["file"])
        return x

    # 1. control
    ctrl, flagged = [], set()
    for r in P["control"]:
        x = attach(r)
        if r["expected_symbol"] is None:
            x["control"] = "no prediction (observed only)"
        elif x["execution"] == "missing":
            x["control"] = "missing"
        else:
            ok = x["observed_symbol"] == "F" and abs(x["delay_from_first_arrival_ns"] -
                                                     r["expected_delay_from_first_arrival_ns"]) <= CTRL_TOL_NS
            x["control"] = "pass" if ok else "FAIL"
        if x["control"] in ("missing", "FAIL"):
            flagged.add((r["seed"], r["cell"]))
        ctrl.append(x)
    control = dict(n=len(ctrl), tally=dict(Counter(x["control"] for x in ctrl)),
                   flagged_cells=[list(k) for k in sorted(flagged)], rows=ctrl)
    print("CONTROL", json.dumps(control["tally"]), "flagged", control["flagged_cells"])

    rows = [attach(r) for r in P["readings"]]
    comp = [attach(r) for r in P["complement"]]
    sealed = {key(r["seed"], r["cell"], r["dates_p1_p2_us"]) for r in P["control"] + P["readings"] + P["complement"]}
    unmatched = [dict(seed=k[0], cell=k[1], p1_ns=k[2], p2_ns=k[3], file=obs[k]["file"]) for k in sorted(obs) if k not in sealed]

    def score(rs, analysis, p):
        T = len(rs)
        inn = [x for x in rs if analysis in x["analyses"]]
        np_ = T - len(inn)
        t = dict(targeted=T, no_prediction=np_, analysable=len(inn))
        calls = [x for x in inn if callof(x, p) in ("F", "s")]
        t["abstention"] = sum(1 for x in inn if callof(x, p) == "abstain")
        t["abstained_observed"] = dict(Counter(x.get("observed_symbol", "missing") for x in inn if callof(x, p) == "abstain"))
        t["calls"] = len(calls)
        t["coverage_all_targeted"] = f"{len(calls)}/{T}"
        t["coverage_analysable"] = f"{len(calls)}/{len(inn)}"
        t["issued_not_verified"] = sum(1 for x in calls if x["execution"] == "missing")
        for sym in ("s", "F"):
            g = [x for x in calls if callof(x, p) == sym]
            gv = [x for x in g if x["execution"] == "reading done"]
            ok = [x for x in gv if x["observed_symbol"] == sym]
            t[f"{sym}_calls"] = dict(issued=len(g), verified=len(gv), right=len(ok), wrong=len(gv) - len(ok),
                                     right_over_verified=f"{len(ok)}/{len(gv)}",
                                     distinct_cells=len({(x["seed"], x["cell"]) for x in g}),
                                     distinct_seeds=len({x["seed"] for x in g}))
        wrong = [x for x in calls if x["execution"] == "reading done" and x["observed_symbol"] != callof(x, p)]
        called = {(x["seed"], x["cell"]) for x in calls}
        errc = {(x["seed"], x["cell"]) for x in wrong}
        t["cells_with_error"] = f"{len(errc)}/{len(called)}"
        t["seeds_affected"] = len({s for s, _ in errc})
        t["flagged_cells_with_calls"] = sorted([list(k) for k in called & flagged])
        t["wrong_calls"] = [dict(seed=x["seed"], cell=x["cell"], sep_us=x["sep_us"], order=x["order"], call=callof(x, p),
                                 expected_margin_ns=None if p == "always_F" else x[p]["expected_margin_ns"],
                                 observed_symbol=x["observed_symbol"], signed_margin_ns=x["signed_margin_ns"],
                                 flagged=(x["seed"], x["cell"]) in flagged) for x in wrong]
        return t

    def tally(rs, by_sep=True):
        out = {}
        for a in ("primary", "secondary"):
            out[a] = {}
            for p in PRED:
                d = dict(total=score(rs, a, p))
                for rng in sorted({x["range"] for x in rs}):
                    d[f"range_{rng}"] = score([x for x in rs if x["range"] == rng], a, p)
                if by_sep:
                    d["by_sep"] = {f"{s / 10:.1f}": score([x for x in rs if tenths(x) == s], a, p)
                                   for s in sorted({tenths(x) for x in rs})}
                out[a][p] = d
        return out

    marked = sorted({(x["seed"], x["cell"]) for x in P["calibration"] if x.get("flag")})

    def without(rs, ex):
        return [x for x in rs if (x["seed"], x["cell"]) not in set(ex)]

    def comp_tally(cs):
        t = tally(cs, by_sep=False)
        for a in ("primary", "secondary"):
            for p in PRED:
                t[a][p]["network_order"] = score([x for x in cs if x["network_order"]], a, p)
                t[a][p]["observed_in_network"] = score([x for x in cs if x["observed_in_network"]], a, p)
        return t

    main_t = dict(reference_all_cells=tally(rows), informative_without_marked_cells=tally(without(rows, marked)))
    comp_t = dict(reference_all_cells=comp_tally(comp), informative_without_marked_cells=comp_tally(without(comp, marked)))

    # 6. owner table (description only)
    def owner(analysis, ex):
        rs = [x for x in without(rows + comp, ex) if analysis in x["analyses"]]
        cells = sorted({(x["seed"], x["cell"]) for x in rs})
        groups = {"0.8": [x for x in rs if x["part"] == "main" and x["range"] == "main" and tenths(x) == 8],
                  "1.6": [x for x in rs if x["part"] == "main" and x["range"] == "main" and tenths(x) == 16],
                  "2.0 complement": [x for x in rs if x["part"] == "complement"],
                  "widened 2.4-9.6": [x for x in rs if x["range"] == "widened"]}
        tab, conf = {}, {}
        for g, gr in groups.items():
            byc = {c: [x for x in gr if (x["seed"], x["cell"]) == c] for c in cells}
            calls = lambda c: [callof(x, "variant") for x in byc[c]]
            if g != "widened 2.4-9.6":
                assert not any({"F", "s"} <= set(calls(c)) for c in cells), f"a cell has both F and s calls at {g}"
            err = sorted(c for c in cells if any(x["execution"] == "reading done" and callof(x, "variant") in ("F", "s")
                                                 and x["observed_symbol"] != callof(x, "variant") for x in byc[c]))
            ok_s = [x for x in gr if callof(x, "variant") == "s" and x["execution"] == "reading done"
                    and x["observed_symbol"] == "s"]
            conf[g] = ok_s
            tab[g] = dict(
                readings=len(gr), calls=dict(Counter(callof(x, "variant") for x in gr)),
                missing_readings=sum(1 for x in gr if x["execution"] == "missing"),
                issued_not_verified=sum(1 for x in gr if x["execution"] == "missing" and callof(x, "variant") in ("F", "s")),
                cells_with_F_call=sum(1 for c in cells if "F" in calls(c)),
                cells_with_s_call=sum(1 for c in cells if "s" in calls(c)),
                cells_with_abstentions_only=sum(1 for c in cells if calls(c) and set(calls(c)) == {"abstain"}),
                cells_with_at_least_one_error=len(err), error_cells=[list(c) for c in err],
                s_calls_right_over_verified=f"{len(ok_s)}/{sum(1 for x in gr if callof(x, 'variant') == 's' and x['execution'] == 'reading done')}",
                F_calls_right_over_verified=f"{sum(1 for x in gr if callof(x, 'variant') == 'F' and x['execution'] == 'reading done' and x['observed_symbol'] == 'F')}/"
                                            f"{sum(1 for x in gr if callof(x, 'variant') == 'F' and x['execution'] == 'reading done')}")
        zone = ("0.8", "1.6", "2.0 complement")
        zerr = sorted({tuple(c) for g in zone for c in tab[g]["error_cells"]})
        zinv = sum(tab[g]["issued_not_verified"] for g in zone)
        zs = [x for g in zone for x in conf[g]]
        n_all = sum(len(v) for v in conf.values())
        n_hi = len(conf["widened 2.4-9.6"])
        crit = dict(
            no_error_at_0_8_1_6_2_0=dict(value=False if zerr else (True if zinv == 0 else None),
                                         error_cells=[list(c) for c in zerr], issued_not_verified=zinv, complete=zinv == 0,
                                         note="value is null when no error is seen but some zone calls are unverified"),
            correct_s_on_at_least_2_seeds_in_zone=dict(
                value=len({x["seed"] for x in zs}) >= 2, correct_s_calls=len(zs),
                distinct_cells=len({(x["seed"], x["cell"]) for x in zs}), distinct_seeds=len({x["seed"] for x in zs}),
                cells=sorted([list(c) for c in {(x["seed"], x["cell"]) for x in zs}])),
            confirmed_silences_only_above_2_0=dict(
                value=None if n_all == 0 else n_all == n_hi, confirmed_s_total=n_all, confirmed_s_above_2_0=n_hi,
                confirmed_s_in_zone=len(zs), widened_s_calls_right_over_verified=tab["widened 2.4-9.6"]["s_calls_right_over_verified"],
                note="value is null when there is no confirmed silence at all"))
        return dict(predictor="variant", analysis=analysis, cells=len(cells), excluded=[list(c) for c in ex],
                    ranges=tab, criterion_inputs=crit, near_threshold=[
                        dict(seed=x["seed"], cell=x["cell"], part=x["part"], sep_us=x["sep_us"], order=x["order"],
                             call=x["variant"]["call"], predicted_margin_ns=x["variant"]["expected_margin_ns"],
                             execution=x["execution"], observed_symbol=x.get("observed_symbol"),
                             observed_signed_margin_ns=x.get("signed_margin_ns"))
                        for g in zone for x in groups[g] if "variant" in x and (
                            (x["variant"]["call"] == "F" and x["variant"]["expected_margin_ns"] < 150) or
                            (x["variant"]["call"] == "s" and x["variant"]["expected_margin_ns"] > -250))],
                    legend="a cell counts under each kind of call it received in the range; at 0.8, 1.6 and 2.0 no "
                           "cell can count under both F and s (asserted); in the widened range one cell can",
                    note="description only; the decision is the owner's (OWNER_CRITERION_STEP3.md); the criterion "
                         "cannot be declared met while a zone call is unverified")

    ctrl_failed = tuple(sorted({(x["seed"], x["cell"]) for x in ctrl if x["control"] == "FAIL"}))
    reading_rule = ('"reference_all_cells" is the REFERENCE tally; every "informative_without_..." variant is information '
                    'only and can neither rescue nor create a failure')
    owner_t = {a: dict(reference_all_cells=owner(a, ()),
                       informative_without_43683_c1_1=owner(a, OWNER_EXCLUDE[:1]),
                       informative_without_43683_c1_1_and_86904_c1_1=owner(a, OWNER_EXCLUDE),
                       informative_without_control_failed_cells=owner(a, ctrl_failed))
               for a in ("primary", "secondary")}

    # 4. descriptive
    switch = []
    for (s, c) in sorted({(x["seed"], x["cell"]) for x in rows}):
        for o in ("p1 ahead", "p2 ahead"):
            g = sorted((x for x in rows if (x["seed"], x["cell"], x["order"]) == (s, c, o)), key=lambda x: x["sep_us"])
            seq = [(x["sep_us"], x.get("observed_symbol", "missing")) for x in g]
            syms = [y for _, y in seq]
            complete = "missing" not in syms
            mono = complete and all(not (a == "s" and b == "F") for a, b in zip(syms, syms[1:]))
            e = dict(seed=s, cell=c, order=o, complete=complete, monotone=mono)
            if mono:
                fs = [sp for sp, y in seq if y == "F"]
                ss = [sp for sp, y in seq if y == "s"]
                e.update(last_F_sep_us=max(fs) if fs else None, first_s_sep_us=min(ss) if ss else None)
            else:
                e["sequence"] = seq
            switch.append(e)
    allF = [x for x in rows + comp if x.get("observed_symbol") == "F"]
    late = [dict(seed=x["seed"], cell=x["cell"], part=x["part"], sep_us=x["sep_us"], order=x["order"],
                 signed_margin_ns=x["signed_margin_ns"]) for x in allF if x["signed_margin_ns"] < 0]
    late_wm = [x for x in late if (x["seed"], x["cell"]) not in set(marked)]
    allF_wm = [x for x in allF if (x["seed"], x["cell"]) not in set(marked)]
    obs_only = [dict(seed=x["seed"], cell=x["cell"], part=x["part"], sep_us=x["sep_us"], order=x["order"],
                     reason=x.get("reason"), observed_symbol=x.get("observed_symbol", "missing"))
                for x in rows + comp if not x["analyses"]]

    out = dict(format="xor-step3-results/1", prediction=dict(file=pred_p.name, sha256=sha(pred_p)),
               unmatched_replay_observations=dict(count=len(unmatched), list=unmatched),
               marked_cells=[list(c) for c in marked], control=control, main=main_t, complement=comp_t,
               reading_rule=reading_rule, owner_table=owner_t, switch_points=switch,
               late_latches=dict(negative=len(late), of_observed_F=len(allF), list=late,
                                 informative_without_marked_cells=dict(negative=len(late_wm), of_observed_F=len(allF_wm))),
               observed_only=dict(tally=dict(Counter(x["observed_symbol"] for x in obs_only)), rows=obs_only),
               replays_used=used, replays_rejected=rejected, readings=rows, complement_readings=comp)
    out_p.write_bytes(canon(out))
    for name, t in [(f"{n} {v}", T[v]) for n, T in (("MAIN", main_t), ("COMPLEMENT", comp_t)) for v in T]:
        for a in ("primary", "secondary"):
            for p in PRED:
                x = t[a][p]["total"]
                print(f"{name} | {a:9s} {p:8s} s {x['s_calls']['right_over_verified']} (cells {x['s_calls']['distinct_cells']}) "
                      f"abst {x['abstention']} | cov {x['coverage_all_targeted']} / {x['coverage_analysable']} "
                      f"| F {x['F_calls']['right_over_verified']} | err cells {x['cells_with_error']} seeds {x['seeds_affected']} "
                      f"| np {x['no_prediction']} inv {x['issued_not_verified']}")
    print("READING RULE:", reading_rule)
    for v, o in [(f"{a} {v}", o) for a in owner_t for v, o in owner_t[a].items()]:
        print(f"OWNER {v} ({o['cells']} cells, excluded {o['excluded']}):")
        for g, r in o["ranges"].items():
            print(f"  {g:16s} F-cells {r['cells_with_F_call']} s-cells {r['cells_with_s_call']} "
                  f"abst-only {r['cells_with_abstentions_only']} err-cells {r['cells_with_at_least_one_error']} "
                  f"| s {r['s_calls_right_over_verified']} F {r['F_calls_right_over_verified']} inv {r['issued_not_verified']}")
        print("  criterion inputs", json.dumps({k: d["value"] for k, d in o["criterion_inputs"].items()}))
        for x in o["near_threshold"]:
            print(f"  near threshold: {x['seed']} {x['cell']} {x['part']} {x['sep_us']} {x['order']} call {x['call']} "
                  f"predicted {x['predicted_margin_ns']:.2f} observed {x['observed_symbol']} {x['observed_signed_margin_ns']}")
    print("unmatched replay observations", len(unmatched), [(u["seed"], u["cell"], u["p1_ns"], u["p2_ns"]) for u in unmatched])
    print("marked cells", marked, "| late latches", len(late), "of", len(allF), "| observed-only", out["observed_only"]["tally"],
          "| replays used", len(used), "rejected", len(rejected))


if __name__ == "__main__":
    main()
