"""XOR step 2: opening the tables (PLAN_STEP2.md §5, at research/xor-step1 08c0258b). Development only.
Written before any step-2 replay result was read.

  analyze_step2.py PREDICTION_STEP2.json OUT.json REPLAY_JSON [REPLAY_JSON ...]

Each REPLAY_JSON is a grid_replay3.py output (replay.json). For each studied cell it carries the dates the cell
received in slot 2 (times_us) and the slot-2 read (latch, emission). A replay is used only if status == "done" and
deck_identical is true; a reading whose replay is missing or unusable is "issued, not verified" (or, for a no-prediction
reading, simply "missing"). A reading is matched by (seed, cell, dates p1/p2 in us); two usable replays of the same
reading must agree on the symbol, else the script stops.

Observed symbol: F if the slot-2 read of the cell has an emission, else s. Observed margin (ns) = (earlier arrival +
20 us) - latch, or "undefined (no latch in the window)" for s.

Reported (decision and execution kept apart):
  - first: F calls confirmed among the issued F calls at non-zero separation, with V (verified) and P - V;
  - s calls: confirmed among issued, or "zero s calls; s accuracy not estimable";
  - every wrong call (seed, cell, sep, mean, order, expected and observed margins);
  - the full table (180) and the main table (160 non-zero) by separation; coverage P/T and P/(T - N_np);
  - distinct cells and seeds carrying F calls and s calls; abstentions with observed symbol (not scored);
  - the observed symbol of "no prediction" readings, when replayed (reported, never scored).
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

TU_NS = 20000


def canon(o):
    return (json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


pred_p, out_p = Path(sys.argv[1]), Path(sys.argv[2])
pred = json.loads(pred_p.read_text())
R = pred["readings"]
assert len(R) == pred["targeted"], (len(R), pred["targeted"])
print("targeted readings:", len(R))

obs, used, rejected = {}, [], []
for p in map(Path, sys.argv[3:]):
    rj = json.loads(p.read_text())
    ok = rj.get("status") == "done" and rj.get("deck_identical") is True
    seed = int(rj["instance"].split("_")[1])
    if not ok:
        rejected.append(dict(file=str(p), status=rj.get("status"), deck_identical=rj.get("deck_identical")))
        continue
    used.append(dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), seed=seed, case=rj.get("case")))
    s2 = rj["slots"][2]
    for c, dates in rj["times_us"].items():
        r = [x for x in s2["reads"] if f"c{x['layer']}_{x['index']}" == c][0]
        arr = [(a - s2["T"]) / 1000 for a in r["arrivals"]]
        assert [round(a, 3) for a in arr] == [round(d, 3) for d in dates], (p, c, arr, dates)
        sym = "F" if r["emission"] is not None else "s"
        lat = None if r["latch"] is None else r["latch"] - s2["T"]
        m = None if lat is None else round(min(dates) * 1000) + TU_NS - lat
        key = (seed, c, round(dates[0], 3), round(dates[1], 3))
        if key in obs and obs[key]["symbol"] != sym:
            sys.exit(f"ERROR: two replays of {key} disagree: {obs[key]['symbol']} vs {sym}")
        obs[key] = dict(symbol=sym, latch_from_T_ns=lat, observed_margin_ns=m, file=p.name)

rows = []
for r in R:
    key = (r["seed"], r["cell"], round(r["dates_p1_p2_us"][0], 3), round(r["dates_p1_p2_us"][1], 3))
    o = obs.get(key)
    x = dict(r)
    x["execution"] = "reading done" if o else "missing"
    if o:
        x.update(observed_symbol=o["symbol"], observed_margin_ns=o["observed_margin_ns"], replay_file=o["file"])
    if r["decision"] in ("F", "s"):
        x["verification"] = ("correct" if o["symbol"] == r["decision"] else "wrong") if o else "issued, not verified"
    rows.append(x)


def table(rs):
    t = {}
    for sep in (0.0, 0.8, 1.2, 1.6):
        g = [x for x in rs if x["sep_us"] == sep]
        if not g:
            continue
        t[str(sep)] = dict(n=len(g), decisions=dict(Counter(x["decision"] for x in g)),
                           no_prediction_reasons=dict(Counter(x.get("reason") for x in g if x["decision"] == "no prediction")),
                           verification=dict(Counter(x["verification"] for x in g if "verification" in x)),
                           missing=sum(1 for x in g if x["execution"] == "missing"))
    T = len(rs)
    P = sum(1 for x in rs if x["decision"] in ("F", "s"))
    Nnp = sum(1 for x in rs if x["decision"] == "no prediction")
    V = sum(1 for x in rs if x.get("verification") in ("correct", "wrong"))
    tot = dict(T=T, P=P, N_np=Nnp, Ab=sum(1 for x in rs if x["decision"] == "abstain"), V=V, P_minus_V=P - V,
               coverage_P_over_T=f"{P}/{T}", coverage_P_over_T_minus_Nnp=f"{P}/{T - Nnp}")
    for k in ("F", "s"):
        g = [x for x in rs if x["decision"] == k]
        gv = [x for x in g if x.get("verification") in ("correct", "wrong")]
        tot[f"{k}_calls"] = dict(issued=len(g), verified=len(gv), correct=sum(1 for x in gv if x["verification"] == "correct"),
                                 wrong=sum(1 for x in gv if x["verification"] == "wrong"),
                                 issued_not_verified=len(g) - len(gv),
                                 distinct_cells=len({(x["seed"], x["cell"]) for x in g}), distinct_seeds=len({x["seed"] for x in g}))
    return dict(by_separation=t, totals=tot)


full, main = table(rows), table([x for x in rows if x["sep_us"] != 0.0])
wrong = [{k: x.get(k) for k in ("seed", "cell", "sep_us", "mean_us", "order", "dates_p1_p2_us", "decision", "expected_margin_ns",
                                 "observed_symbol", "observed_margin_ns", "replay_file")} for x in rows if x.get("verification") == "wrong"]
abst = [{k: x.get(k) for k in ("seed", "cell", "sep_us", "mean_us", "order", "expected_margin_ns", "observed_symbol", "observed_margin_ns")}
        for x in rows if x["decision"] == "abstain"]
nopred = [{k: x.get(k) for k in ("seed", "cell", "sep_us", "mean_us", "order", "reason", "m_cal_diagnostic_ns", "observed_symbol",
                                  "observed_margin_ns")} for x in rows if x["decision"] == "no prediction"]
mF = main["totals"]["F_calls"]
lead = (f"Non-zero separation: {mF['correct']} F calls confirmed of {mF['issued']} issued; "
        f"verified V = {mF['verified']}, issued not verified P - V = {mF['issued_not_verified']}; wrong = {mF['wrong']}.")
s_line = ("zero s calls; s accuracy not estimable." if full["totals"]["s_calls"]["issued"] == 0 else
          f"s calls: {full['totals']['s_calls']['correct']} confirmed of {full['totals']['s_calls']['issued']} issued "
          f"(verified {full['totals']['s_calls']['verified']}).")
out = dict(format="xor-step2-results/1", prediction=dict(file=pred_p.name, sha256=hashlib.sha256(pred_p.read_bytes()).hexdigest()),
           lead=lead, s_line=s_line, full_table=full, main_table=main, wrong_calls=wrong, abstentions=abst,
           no_prediction_observed=nopred, replays_used=used, replays_rejected=rejected, readings=rows)
out_p.write_bytes(canon(out))
print(lead)
print(s_line)
print("FULL", json.dumps(full["totals"]))
print("MAIN", json.dumps(main["totals"]))
for sep, v in full["by_separation"].items():
    print(" sep", sep, json.dumps(v))
print("wrong calls:", len(wrong))
for w in wrong:
    print("  ", json.dumps(w))
print("replays used", len(used), "rejected", len(rejected))
