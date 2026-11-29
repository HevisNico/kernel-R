"""XOR step 3: opening the tables (PLAN_STEP3.md, approved, public at 5edd3367). Development only.
Written before any step-3 calibration record or replay result was read; tested on synthetic inputs only.

  analyze_step3.py PREDICTION_STEP3.json OUT.json REPLAY_JSON [REPLAY_JSON ...]

Each REPLAY_JSON is a grid_replay3.py output (replay.json). A replay is used only if status == "done" and
deck_identical is true; others are listed as rejected. A reading is matched by (seed, cell, dates p1/p2 rounded to
1 ns); the dates are checked against the slot-2 arrivals. Two usable replays of the same reading must agree on symbol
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
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

TU_NS = 20000
CTRL_TOL_NS = 100
PRED = ("always_F", "original", "variant")


def canon(o):
    return (json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key(seed, cell, d):
    return (seed, cell, round(d[0], 3), round(d[1], 3))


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
            arr = [(a - s2["T"]) / 1000 for a in r["arrivals"]]
            assert [round(a, 3) for a in arr] == [round(x, 3) for x in d], (p, c, arr, d)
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
                    d["by_sep"] = {str(s): score([x for x in rs if x["sep_us"] == s], a, p)
                                   for s in sorted({x["sep_us"] for x in rs})}
                out[a][p] = d
        return out

    main_t = tally(rows)
    comp_t = tally(comp, by_sep=False)
    for a in ("primary", "secondary"):
        for p in PRED:
            comp_t[a][p]["network_order"] = score([x for x in comp if x["network_order"]], a, p)
            comp_t[a][p]["observed_in_network"] = score([x for x in comp if x["observed_in_network"]], a, p)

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
    obs_only = [dict(seed=x["seed"], cell=x["cell"], part=x["part"], sep_us=x["sep_us"], order=x["order"],
                     reason=x.get("reason"), observed_symbol=x.get("observed_symbol", "missing"))
                for x in rows + comp if not x["analyses"]]

    out = dict(format="xor-step3-results/1", prediction=dict(file=pred_p.name, sha256=sha(pred_p)),
               control=control, main=main_t, complement=comp_t, switch_points=switch,
               late_latches=dict(negative=len(late), of_observed_F=len(allF), list=late),
               observed_only=dict(tally=dict(Counter(x["observed_symbol"] for x in obs_only)), rows=obs_only),
               replays_used=used, replays_rejected=rejected, readings=rows, complement_readings=comp)
    out_p.write_bytes(canon(out))
    for name, t in (("MAIN", main_t), ("COMPLEMENT", comp_t)):
        for a in ("primary", "secondary"):
            for p in PRED:
                x = t[a][p]["total"]
                print(f"{name} {a:9s} {p:8s} s {x['s_calls']['right_over_verified']} (cells {x['s_calls']['distinct_cells']}) "
                      f"abst {x['abstention']} | cov {x['coverage_all_targeted']} / {x['coverage_analysable']} "
                      f"| F {x['F_calls']['right_over_verified']} | err cells {x['cells_with_error']} seeds {x['seeds_affected']} "
                      f"| np {x['no_prediction']} inv {x['issued_not_verified']}")
    print("late latches", len(late), "of", len(allF), "| observed-only", out["observed_only"]["tally"],
          "| replays used", len(used), "rejected", len(rejected))


if __name__ == "__main__":
    main()
