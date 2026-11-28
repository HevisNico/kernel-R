"""XOR step 2b: opening the tables (PLAN_STEP2B.md, sealed at 29d1ec4b; NOTE_DESCRIPTIVE_2B.md at 0145f2ef).
Development only. Written before any step-2b replay result existed, and tested on synthetic inputs only.

  analyze_step2b.py PREDICTION_STEP2B.json NOTE_DESCRIPTIVE_2B.md OUT.json OUT_TABLE.md REPLAY_JSON [REPLAY_JSON ...]

Each REPLAY_JSON is a grid_replay3.py output (replay.json). A replay is used only if status == "done" and
deck_identical is true; others are listed as rejected. Its slot-2 read of each studied cell gives the dates (checked
against times_us), the observed symbol (F if the read has an emission, else s) and the latch. A reading is matched by
(seed, cell, dates p1/p2 rounded to 1 ns). Two usable replays of the same reading must agree on symbol and latch, else
the script stops.

1. CONTROL FIRST (PLAN §3). Every control reading (1.6 us, 40 readings) must be replayed and must reproduce step 2
   exactly: the same symbol and the same latch time from T (ns, to 1e-6). Any difference or any missing control
   reading BLOCKS the opening: the script writes only the control result and exits with status 2.
2. For each analysis (primary 18, secondary 13) and each predictor (always_F, original, variant), from the sealed calls:
   coverage (calls / targeted); F and s calls separately, each with issued, verified, correct, wrong, issued-not-
   verified, distinct cells and seeds; abstentions with their observed symbol (not scored); the list of wrong calls
   with expected and observed margins; the same by separation. Every table carries the regime note.
3. What the K0 filter removes: the same table on the 5 cells of the primary analysis that are not secondary.
4. Out of reach (sealed, PREDICTION reach): cells with no s call up to B_max under each rule, no replacement.
5. Observed s onset: per cell and order, the smallest swept separation with s observed (None if no s up to B_max;
   "incomplete" if a reading is missing). Spearman rank correlations (average ranks for ties; a cell with no observed s
   is ranked last, tied) of the stop margin and of m_cal against the first-s separation, on the 18 and on the 13,
   per order and pooled (the smaller of the two orders). Descriptive only, no threshold and no verdict. The stop
   margins are read from the table of NOTE_DESCRIPTIVE_2B.md; the filled table is written to OUT_TABLE.md (the sealed
   note itself is not modified).
6. The observed-only cells (76876 c1_1, 96067 c1_0, need = 3): their observed symbols, never scored.
"""
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

TU_NS = 20000
REGIME = "separations beyond 1.6 us are not the network's regime"
PREDICTORS = ("always_F", "original", "variant")


def canon(o):
    return (json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def key(seed, cell, d):
    return (seed, cell, round(d[0], 3), round(d[1], 3))


def call_of(r, pred):
    return "F" if pred == "always_F" else r[pred]["call"]


def emargin(r, pred):
    return None if pred == "always_F" else r[pred]["expected_margin_ns"]


def ranks(xs):
    """Average ranks (1-based); math.inf values tie at the top."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    rk = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for t in range(i, j + 1):
            rk[order[t]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def spearman(xs, ys):
    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    return None if sxx == 0 or syy == 0 else sxy / math.sqrt(sxx * syy)


def main():
    pred_p, note_p, out_p, tab_p = map(Path, sys.argv[1:5])
    pred = json.loads(pred_p.read_text())
    R, C = pred["readings"], pred["control"]
    SEPS = pred["seps_us"]
    prim = {tuple(x) for x in pred["cellsets"]["primary"]}
    sec = {tuple(x) for x in pred["cellsets"]["secondary"]}
    assert len(prim) == 18 and len(sec) == 13 and sec <= prim

    # stop margins from the note's table
    stop = {}
    for line in note_p.read_text().splitlines():
        m = re.match(r"\|\s*(\d{5})\s*\|\s*(c1_[01])\s*\|\s*[^|]*\|\s*[^|]*\|\s*([−-]?\d+)", line)
        if m and (int(m.group(1)), m.group(2)) in prim:
            stop[(int(m.group(1)), m.group(2))] = int(m.group(3).replace("−", "-"))
    assert set(stop) == prim, sorted(prim - set(stop))

    # observations
    obs, used, rejected = {}, [], []
    for p in map(Path, sys.argv[5:]):
        rj = json.loads(p.read_text())
        if not (rj.get("status") == "done" and rj.get("deck_identical") is True):
            rejected.append(dict(file=str(p), status=rj.get("status"), deck_identical=rj.get("deck_identical")))
            continue
        seed = int(rj["instance"].split("_")[1])
        used.append(dict(file=str(p), sha256=sha(p), seed=seed, case=rj.get("case")))
        s2 = rj["slots"][2]
        for c, dates in rj["times_us"].items():
            r = [x for x in s2["reads"] if f"c{x['layer']}_{x['index']}" == c][0]
            arr = [(a - s2["T"]) / 1000 for a in r["arrivals"]]
            assert [round(a, 3) for a in arr] == [round(d, 3) for d in dates], (p, c, arr, dates)
            sym = "F" if r["emission"] is not None else "s"
            lat = None if r["latch"] is None else r["latch"] - s2["T"]
            m = None if lat is None else round(min(dates) * 1000) + TU_NS - lat
            k = key(seed, c, dates)
            o = dict(symbol=sym, latch_from_T_ns=lat, observed_margin_ns=m, file=str(p))
            if k in obs and (obs[k]["symbol"], obs[k]["latch_from_T_ns"]) != (sym, lat):
                sys.exit(f"ERROR: two replays of {k} disagree: {obs[k]} vs {o}")
            obs[k] = o

    # 1. control
    ctrl_rows, ctrl_bad = [], []
    for c in C:
        o = obs.get(key(c["seed"], c["cell"], c["dates_p1_p2_us"]))
        row = dict(seed=c["seed"], cell=c["cell"], order=c["order"], expected_symbol=c["expected_symbol"],
                   expected_latch_from_T_ns=c["expected_latch_from_T_ns"])
        if o is None:
            row["status"] = "missing"
        else:
            row.update(observed_symbol=o["symbol"], observed_latch_from_T_ns=o["latch_from_T_ns"])
            el, ol = c["expected_latch_from_T_ns"], o["latch_from_T_ns"]
            same_latch = (el is None and ol is None) or (el is not None and ol is not None and abs(el - ol) < 1e-6)
            row["status"] = "reproduced" if (o["symbol"] == c["expected_symbol"] and same_latch) else "DIFFERENT"
        if row["status"] != "reproduced":
            ctrl_bad.append(row)
        ctrl_rows.append(row)
    control = dict(n=len(C), reproduced=len(C) - len(ctrl_bad), not_reproduced=ctrl_bad, rows=ctrl_rows)
    base = dict(format="xor-step2b-results/1", prediction=dict(file=pred_p.name, sha256=sha(pred_p)),
                note=dict(file=note_p.name, sha256=sha(note_p)), regime_note=REGIME, control=control,
                replays_used=used, replays_rejected=rejected)
    print(f"CONTROL: {control['reproduced']}/{control['n']} reproduced exactly")
    if ctrl_bad:
        base["blocked"] = "the control does not reproduce step 2: the tables are NOT opened (PLAN §3)"
        out_p.write_bytes(canon(base))
        for b in ctrl_bad:
            print("  ", json.dumps(b))
        print("BLOCKED: tables not opened")
        sys.exit(2)

    # attach observations to the grid readings
    rows = []
    for r in R:
        o = obs.get(key(r["seed"], r["cell"], r["dates_p1_p2_us"]))
        x = dict(r)
        x["execution"] = "reading done" if o else "missing"
        if o:
            x.update(observed_symbol=o["symbol"], observed_margin_ns=o["observed_margin_ns"], replay_file=o["file"])
        rows.append(x)

    def score(g, p):
        t = dict(targeted=len(g))
        calls = [x for x in g if call_of(x, p) in ("F", "s")]
        t["calls"] = len(calls)
        t["coverage"] = f"{len(calls)}/{len(g)}"
        for sym in ("F", "s"):
            gi = [x for x in g if call_of(x, p) == sym]
            gv = [x for x in gi if x["execution"] == "reading done"]
            ok = [x for x in gv if x["observed_symbol"] == sym]
            t[f"{sym}_calls"] = dict(issued=len(gi), verified=len(gv), correct=len(ok), wrong=len(gv) - len(ok),
                                     issued_not_verified=len(gi) - len(gv),
                                     accuracy=None if not gv else f"{len(ok)}/{len(gv)}",
                                     distinct_cells=len({(x["seed"], x["cell"]) for x in gi}),
                                     distinct_seeds=len({x["seed"] for x in gi}))
        ab = [x for x in g if call_of(x, p) == "abstain"]
        t["abstain"] = dict(n=len(ab), observed=dict(Counter(x.get("observed_symbol", "missing") for x in ab)))
        t["wrong_calls"] = [dict(seed=x["seed"], cell=x["cell"], sep_us=x["sep_us"], order=x["order"],
                                 call=call_of(x, p), expected_margin_ns=emargin(x, p), observed_symbol=x["observed_symbol"],
                                 observed_margin_ns=x["observed_margin_ns"])
                            for x in g if call_of(x, p) in ("F", "s") and x["execution"] == "reading done"
                            and x["observed_symbol"] != call_of(x, p)]
        return t

    def analysis(cells):
        g = [x for x in rows if (x["seed"], x["cell"]) in cells]
        res = dict(cells=len(cells), seeds=len({s for s, _ in cells}), regime_note=REGIME,
                   missing=sum(1 for x in g if x["execution"] == "missing"))
        for p in PREDICTORS:
            res[p] = dict(total=score(g, p), by_sep={str(s): score([x for x in g if x["sep_us"] == s], p) for s in SEPS})
        return res

    removed = prim - sec
    A = dict(primary=analysis(prim), secondary=analysis(sec), removed_by_K0_filter=analysis(removed))
    reach = {k: [e for e in v["reach"] if e["out_of_reach_original"] or e["out_of_reach_variant"]]
             for k, v in pred["analyses"].items()}

    # 5. observed s onset and Spearman
    onset = {}
    for (s, c) in sorted(prim):
        d = dict(seed=s, cell=c, stop_margin=stop[(s, c)], m_cal_ns=next(x["m_cal_ns"] for x in rows
                                                                          if (x["seed"], x["cell"]) == (s, c)))
        for o in ("p1 ahead", "p2 ahead"):
            g = sorted((x for x in rows if (x["seed"], x["cell"]) == (s, c) and x["order"] == o), key=lambda x: x["sep_us"])
            if any(x["execution"] == "missing" for x in g):
                d[o] = "incomplete"
            else:
                f = [x["sep_us"] for x in g if x["observed_symbol"] == "s"]
                d[o] = min(f) if f else None
        vals = [d[o] for o in ("p1 ahead", "p2 ahead")]
        d["pooled"] = "incomplete" if "incomplete" in vals else (None if vals == [None, None] else
                                                                  min(v for v in vals if v is not None))
        d["non_monotone"] = {o: any(x["observed_symbol"] == "F" and isinstance(d[o], float) and x["sep_us"] > d[o]
                                    for x in rows if (x["seed"], x["cell"]) == (s, c) and x["order"] == o
                                    and x["execution"] == "reading done") for o in ("p1 ahead", "p2 ahead")}
        onset[(s, c)] = d

    def corr(cells, which):
        out = {}
        for o in ("p1 ahead", "p2 ahead", "pooled"):
            ds = [onset[k] for k in sorted(cells)]
            if any(x[o] == "incomplete" for x in ds):
                out[o] = "incomplete"
                continue
            y = [math.inf if x[o] is None else x[o] for x in ds]
            out[o] = dict(rho=spearman([x[which] for x in ds], y), n=len(ds),
                          no_s_up_to_B_max=sum(1 for x in ds if x[o] is None))
        return out

    spear = {a: dict(stop_margin=corr(cs, "stop_margin"), m_cal=corr(cs, "m_cal_ns"))
             for a, cs in (("primary_18", prim), ("secondary_13", sec))}

    # 6. observed-only cells
    oo = [dict(seed=x["seed"], cell=x["cell"], sep_us=x["sep_us"], order=x["order"], reason=x["excluded_reason"],
               observed_symbol=x.get("observed_symbol", "missing"), observed_margin_ns=x.get("observed_margin_ns"))
          for x in rows if not x["analyses"]]

    out = dict(base, analyses=A, out_of_reach_sealed=reach,
               onset=[dict(v, key=list(k)) for k, v in sorted(onset.items())], spearman=spear,
               spearman_note="descriptive only, no threshold, no verdict; stop margin and m_cal are not independent "
                             "(NOTE_DESCRIPTIVE_2B §4)", observed_only=oo, readings=rows)
    out_p.write_bytes(canon(out))

    # the filled table (the sealed note is not modified)
    fmt = lambda v: "none up to B_max" if v is None else str(v)
    lines = ["# XOR step 2b: the s-onset column of NOTE_DESCRIPTIVE_2B.md, filled", "",
             f"From {out_p.name}. {REGIME}. Descriptive only, never scored.", "",
             "| Seed | Cell | g0: stop margin | m_cal (ns) | First sep with s observed (µs): p1 ahead / p2 ahead | pooled |",
             "|---|---|---|---|---|---|"]
    for k in sorted(prim, key=lambda k: (k not in sec, k)):
        d = onset[k]
        lines.append(f"| {k[0]} | {k[1]} | {d['stop_margin']} | {d['m_cal_ns']} | "
                     f"{fmt(d['p1 ahead'])} / {fmt(d['p2 ahead'])} | {fmt(d['pooled'])} |")
    lines += ["", "Spearman rank correlation against the first separation with s observed (no s: ranked last, tied):", "",
              "| Cells | Against | p1 ahead | p2 ahead | pooled |", "|---|---|---|---|---|"]
    rf = lambda v: v if isinstance(v, str) else ("n/a" if v["rho"] is None else f"{v['rho']:+.3f} (no s: {v['no_s_up_to_B_max']})")
    for a, sv in spear.items():
        for which in ("stop_margin", "m_cal"):
            lines.append(f"| {a} | {which} | {rf(sv[which]['p1 ahead'])} | {rf(sv[which]['p2 ahead'])} | {rf(sv[which]['pooled'])} |")
    lines += ["", "The stop margin and m_cal are not independent (NOTE_DESCRIPTIVE_2B §4).", ""]
    tab_p.write_text("\n".join(lines))

    for a in ("primary", "secondary", "removed_by_K0_filter"):
        print(f"{a.upper()} ({A[a]['cells']} cells, {A[a]['seeds']} seeds, missing {A[a]['missing']}) [{REGIME}]")
        for p in PREDICTORS:
            t = A[a][p]["total"]
            print(f"  {p:9s} coverage {t['coverage']:8s} F {t['F_calls']['accuracy']} (issued {t['F_calls']['issued']}, "
                  f"not verified {t['F_calls']['issued_not_verified']})  s {t['s_calls']['accuracy']} (issued "
                  f"{t['s_calls']['issued']}, not verified {t['s_calls']['issued_not_verified']})  abstain {t['abstain']['n']} "
                  f"wrong {len(t['wrong_calls'])}")
    print("out of reach (sealed):", json.dumps({k: len(v) for k, v in reach.items()}))
    print("spearman:", json.dumps(spear))
    print("observed-only:", dict(Counter(x["observed_symbol"] for x in oo)))
    print("replays used", len(used), "rejected", len(rejected))


if __name__ == "__main__":
    main()
