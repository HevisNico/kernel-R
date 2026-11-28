"""XOR step 2b: the sealed predictions (PLAN_STEP2B.md). Development only.

  predict_step2b.py PREDICTION_STEP2.json RESULTS_STEP2.json K_FIT.json B_MAX_US PREDICTION_STEP2B.json

- Cells: the 13 cells with a sealed m_cal in PREDICTION_STEP2.json (unchanged). 67303 c1_1 is an exploration
  (diagnostic m_cal), outside every count.
- Grid: mean 12.0 us; seps 2.4, 3.2, ..., B_MAX (0.8 us steps); both orders ("p1 ahead": port 1 at 12 - s/2).
- Three predictors on every reading, thresholds A = 150, B = 50 ns, on unrounded values:
    always_F:  F
    original:  e = m_cal - 500*sep                  (ns; sep in us)
    variant:   e = m_cal - 500*sep - k*sep^2         (k from K_FIT.json, fitted on sep <= 1.6 us: EXTRAPOLATION beyond)
  call = s if e <= -A, F if e >= +B, abstain otherwise.
- Control: 1.6 us, both orders, the 13 cells; the expected symbol and latch are step 2's observed ones
  (RESULTS_STEP2.json), which the deterministic replay must reproduce exactly.
- Per cell and rule: the first separation with an s call, or "out of reach" if none up to B_MAX.
"""
import hashlib
import json
import sys
from pathlib import Path

A_NS, B_NS = 150, 50
p2_p, r2_p, k_p, bmax, out_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), float(sys.argv[4]), Path(sys.argv[5])
p2, r2, kf = (json.loads(p.read_text()) for p in (p2_p, r2_p, k_p))
K = kf["k_ns_per_us2"]
assert 2.4 <= bmax <= 9.6 + 1e-9 and abs(round(bmax / 0.8) * 0.8 - bmax) < 1e-9, bmax
SEPS = [round(2.4 + 0.8 * i, 1) for i in range(int(round((bmax - 2.4) / 0.8)) + 1)]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def call(e):
    return "s" if e <= -A_NS else ("F" if e >= B_NS else "abstain")


def dates(sep, order):
    lo, hi = round(12.0 - sep / 2, 6), round(12.0 + sep / 2, 6)
    return [lo, hi] if order == "p1 ahead" else [hi, lo]


cells = sorted({(c["seed"], c["cell"]): c["m_cal_ns"] for c in p2["calibration"] if c["m_cal_ns"] is not None}.items())
assert len(cells) == 13, len(cells)
explo = [((c["seed"], c["cell"]), c["m_cal_diagnostic_ns"]) for c in p2["calibration"] if (c["seed"], c["cell"]) == (67303, "c1_1")]
assert explo and explo[0][1] == 119, explo


def reading(seed, cell, m, sep, order, kind):
    eo = m - 500 * sep
    ev = eo - K * sep * sep
    return dict(seed=seed, cell=cell, kind=kind, sep_us=sep, mean_us=12.0, order=order, dates_p1_p2_us=dates(sep, order),
                m_cal_ns=m, always_F="F", original=dict(expected_margin_ns=eo, call=call(eo)),
                variant=dict(expected_margin_ns=ev, call=call(ev)),
                regime_note="beyond 1.6 us: not the network's regime" if sep > 1.6 else None)


rows = [reading(s, c, m, sep, o, "main") for (s, c), m in cells for sep in SEPS for o in ("p1 ahead", "p2 ahead")]
xrows = [reading(s, c, m, sep, o, "exploration (outside every count)") for (s, c), m in explo for sep in SEPS
         for o in ("p1 ahead", "p2 ahead")]
ctrl = []
for (s, c), m in cells:
    for o in ("p1 ahead", "p2 ahead"):
        r = [x for x in r2["readings"] if x["seed"] == s and x["cell"] == c and x["sep_us"] == 1.6 and x["order"] == o][0]
        ctrl.append(dict(seed=s, cell=c, kind="control", sep_us=1.6, mean_us=12.0, order=o, dates_p1_p2_us=dates(1.6, o),
                         expected_symbol=r["observed_symbol"],
                         expected_latch_from_T_ns=None if r.get("observed_margin_ns") is None else
                         round(min(r["dates_p1_p2_us"]) * 1000) + 20000 - r["observed_margin_ns"],
                         step2_observed_margin_ns=r.get("observed_margin_ns")))
reach = []
for (s, c), m in cells:
    d = dict(seed=s, cell=c, m_cal_ns=m)
    for rule in ("original", "variant"):
        firsts = [x["sep_us"] for x in rows if (x["seed"], x["cell"]) == (s, c) and x[rule]["call"] == "s"]
        d[f"first_s_sep_{rule}"] = min(firsts) if firsts else None
        d[f"out_of_reach_{rule}"] = not firsts
    reach.append(d)


def counts(rule):
    from collections import Counter
    if rule == "always_F":
        return {"F": len(rows)}
    return dict(Counter(x[rule]["call"] for x in rows))


out = dict(format="xor-step2b-prediction/1", rule=__doc__.split("\n\n", 1)[1].strip(), A_ns=A_NS, B_ns=B_NS, k_ns_per_us2=K,
           k_note="fitted on sep <= 1.6 us; beyond, an extrapolation (up to 6x the measured range)", B_max_us=bmax, seps_us=SEPS,
           sources=dict(prediction_step2=dict(file=p2_p.name, sha256=sha(p2_p)), results_step2=dict(file=r2_p.name, sha256=sha(r2_p)),
                        k_fit=dict(file=k_p.name, sha256=sha(k_p))),
           targeted=len(rows), counts=dict(always_F=counts("always_F"), original=counts("original"), variant=counts("variant")),
           reach=reach, readings=rows, control=ctrl, exploration=xrows,
           regime_note="separations beyond 1.6 us are not the network's regime")
out_p.write_bytes((json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode())
print("seps", SEPS, "| targeted", len(rows), "| control", len(ctrl), "| exploration", len(xrows), "| k", K)
print("counts", json.dumps(out["counts"]))
for d in reach:
    print("  ", d)
