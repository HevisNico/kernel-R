"""XOR step 2b: the sealed predictions (PLAN_STEP2B.md). Development only.

  predict_step2b.py PREDICTION_STEP2.json RESULTS_STEP2.json K_FIT.json B_MAX_US PREDICTION_STEP2B.json

- Cell set (the owner's decision, one parameter: CELLSETS below):
    primary   = the 18 cells with a simultaneous-F calibration and a defined m_cal: the 13 K0-admitted cells
                (m_cal_ns) plus 67303 c1_0, 67303 c1_1, 95656 c1_0, 95656 c1_1, 96067 c1_1 (official
                m_cal_diagnostic_ns, unchanged), whose seeds are eligible_K0 false;
    secondary = the 13 K0-admitted cells (a subset of primary).
  Out of both: 76876 c1_1 and 96067 c1_0 (their simultaneous calibration is not F). They are replayed anyway (same
  runs); their observed symbols are reported, never scored.
- Grid: the 10 seeds; mean 12.0 us; seps 2.4, 3.2, ..., B_MAX (0.8 us steps); both orders ("p1 ahead": port 1 at
  12 - s/2), net and swap runs; no adaptive stop.
- Three predictors on every primary reading, thresholds A = 150, B = 50 ns, on unrounded values:
    always_F:  F
    original:  e = m_cal - 500*sep                  (ns; sep in us)
    variant:   e = m_cal - 500*sep - k*sep^2         (k from K_FIT.json, fitted on sep <= 1.6 us: EXTRAPOLATION beyond)
  call = s if e <= -A, F if e >= +B, abstain otherwise.
- Control: 1.6 us, both orders, all 10 seeds (20 runs, 40 readings of the 20 cells); the expected symbol and latch are
  step 2's observed ones (RESULTS_STEP2.json), which the deterministic replay must reproduce exactly.
- Per cell and rule: the first separation with an s call, or "out of reach" if none up to B_MAX (no replacement).
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

A_NS, B_NS = 150, 50
EXCLUDED = {(76876, "c1_1"): "simultaneous calibration is not F (slot-2 read is not F)",
            (96067, "c1_0"): "simultaneous calibration is not F (m_cal undefined)"}
p2_p, r2_p, k_p, bmax, out_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), float(sys.argv[4]), Path(sys.argv[5])
p2, r2, kf = (json.loads(p.read_text()) for p in (p2_p, r2_p, k_p))
K = kf["k_ns_per_us2"]
assert 2.4 <= bmax <= 9.6 + 1e-9 and abs(round(bmax / 0.8) * 0.8 - bmax) < 1e-9, bmax
SEPS = [round(2.4 + 0.8 * i, 1) for i in range(int(round((bmax - 2.4) / 0.8)) + 1)]
ORDERS = ("p1 ahead", "p2 ahead")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def call(e):
    return "s" if e <= -A_NS else ("F" if e >= B_NS else "abstain")


def dates(sep, order):
    lo, hi = round(12.0 - sep / 2, 6), round(12.0 + sep / 2, 6)
    return [lo, hi] if order == "p1 ahead" else [hi, lo]


cal = {(c["seed"], c["cell"]): c for c in p2["calibration"]}
assert len(cal) == 20
secondary = sorted(k for k, c in cal.items() if c["m_cal_ns"] is not None)
primary = sorted(k for k, c in cal.items() if c["m_cal_ns"] is not None or c["m_cal_diagnostic_ns"] is not None)
CELLSETS = dict(primary=primary, secondary=secondary)
MCAL = {k: (cal[k]["m_cal_ns"] if cal[k]["m_cal_ns"] is not None else cal[k]["m_cal_diagnostic_ns"]) for k in primary}
assert len(primary) == 18 and len(secondary) == 13 and set(secondary) <= set(primary)
assert sorted(set(cal) - set(primary)) == sorted(EXCLUDED), sorted(set(cal) - set(primary))
assert {k: MCAL[k] for k in primary if k not in secondary} == {(67303, "c1_0"): 2740, (67303, "c1_1"): 119,
                                                               (95656, "c1_0"): 4490, (95656, "c1_1"): 4308,
                                                               (96067, "c1_1"): 3187}
SEEDS = sorted({s for s, _ in cal})
assert len(SEEDS) == 10


def reading(seed, cell, sep, order):
    base = dict(seed=seed, cell=cell, sep_us=sep, mean_us=12.0, order=order, dates_p1_p2_us=dates(sep, order),
                regime_note="beyond 1.6 us: not the network's regime" if sep > 1.6 else None)
    if (seed, cell) in EXCLUDED:
        return dict(base, analyses=[], excluded_reason=EXCLUDED[(seed, cell)], note="observed symbol reported, never scored")
    m = MCAL[(seed, cell)]
    eo = m - 500 * sep
    ev = eo - K * sep * sep
    return dict(base, analyses=["primary"] + (["secondary"] if (seed, cell) in secondary else []), m_cal_ns=m,
                m_cal_source="m_cal_ns (K0 admitted)" if (seed, cell) in secondary else "m_cal_diagnostic_ns (official, eligible_K0 false)",
                always_F="F", original=dict(expected_margin_ns=eo, call=call(eo)), variant=dict(expected_margin_ns=ev, call=call(ev)))


rows = [reading(s, c, sep, o) for (s, c) in sorted(cal) for sep in SEPS for o in ORDERS]
ctrl = []
for (s, c) in sorted(cal):
    for o in ORDERS:
        r = [x for x in r2["readings"] if x["seed"] == s and x["cell"] == c and x["sep_us"] == 1.6 and x["order"] == o]
        assert len(r) == 1, (s, c, o)
        r = r[0]
        ctrl.append(dict(seed=s, cell=c, sep_us=1.6, mean_us=12.0, order=o, dates_p1_p2_us=dates(1.6, o),
                         in_primary=(s, c) in primary, in_secondary=(s, c) in secondary,
                         expected_symbol=r["observed_symbol"],
                         expected_latch_from_T_ns=None if r.get("observed_margin_ns") is None else
                         round(min(r["dates_p1_p2_us"]) * 1000) + 20000 - r["observed_margin_ns"],
                         step2_observed_margin_ns=r.get("observed_margin_ns")))


def summary(name):
    g = [x for x in rows if name in x["analyses"]]
    d = dict(cells=len(CELLSETS[name]), seeds=len({s for s, _ in CELLSETS[name]}), targeted=len(g),
             counts=dict(always_F={"F": len(g)}, original=dict(Counter(x["original"]["call"] for x in g)),
                         variant=dict(Counter(x["variant"]["call"] for x in g))),
             by_sep={str(sep): dict(original=dict(Counter(x["original"]["call"] for x in g if x["sep_us"] == sep)),
                                    variant=dict(Counter(x["variant"]["call"] for x in g if x["sep_us"] == sep))) for sep in SEPS})
    reach = []
    for (s, c) in CELLSETS[name]:
        e = dict(seed=s, cell=c, m_cal_ns=MCAL[(s, c)])
        for rule in ("original", "variant"):
            f = [x["sep_us"] for x in g if (x["seed"], x["cell"]) == (s, c) and x[rule]["call"] == "s"]
            e[f"first_s_sep_{rule}"] = min(f) if f else None
            e[f"out_of_reach_{rule}"] = not f
        reach.append(e)
    d["reach"] = reach
    return d


runs = dict(grid=len(SEPS) * 2 * len(SEEDS), control=2 * len(SEEDS))
runs["total"] = runs["grid"] + runs["control"]
out = dict(format="xor-step2b-prediction/2", rule=__doc__.split("\n\n", 1)[1].strip(), A_ns=A_NS, B_ns=B_NS, k_ns_per_us2=K,
           k_note="fitted on sep <= 1.6 us (the 104 K0 F readings of step 2); beyond, an extrapolation (up to 6x the measured range)",
           B_max_us=bmax, seps_us=SEPS, seeds=SEEDS, runs=runs,
           cellsets={k: [list(x) for x in v] for k, v in CELLSETS.items()},
           excluded=[dict(seed=s, cell=c, reason=r) for (s, c), r in sorted(EXCLUDED.items())],
           sources=dict(prediction_step2=dict(file=p2_p.name, sha256=sha(p2_p)), results_step2=dict(file=r2_p.name, sha256=sha(r2_p)),
                        k_fit=dict(file=k_p.name, sha256=sha(k_p))),
           analyses=dict(primary=summary("primary"), secondary=summary("secondary")),
           readings=rows, control=ctrl, regime_note="separations beyond 1.6 us are not the network's regime")
out_p.write_bytes((json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode())
print("seps", SEPS, "| runs", runs, "| readings", len(rows), "| control", len(ctrl), "| k", K)
for a in ("primary", "secondary"):
    s = out["analyses"][a]
    print(a, s["cells"], "cells", s["seeds"], "seeds", s["targeted"], "targeted", json.dumps(s["counts"]))
    for sep, v in s["by_sep"].items():
        print("   ", sep, json.dumps(v))
    for e in s["reach"]:
        print("   ", e)
