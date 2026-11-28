"""XOR step 2: the sealed prediction (PLAN_STEP2.md §2–§6, research/xor-step1 at 37e0f03d). Development only.

  predict_step2.py DRAW_STEP2.json INST_ROOT PREDICTION_STEP2.json

INST_ROOT/XOR3_<seed>/D/{record.json, prediction.json} are the helpers' stage-D records, verified by sha256 beforehand.

For each of the 10 seeds and each `both` cell (c1_0, c1_1):
  - "no prediction" if the seed's records are missing, prediction.json status != done, or eligible_K0 is false;
  - m_cal = (first arrival + 20 us) - latch, in integer ns, from stage D's slot-2 read of the cell (the third read).
    The first arrival must be T + 2.4 us on both ports (a two-port simultaneous read), and the read must be F (a latch
    and an emission). Otherwise m_cal is undefined: "no prediction".
For each cell, 9 targeted readings (§3): sep 0 at mean 12.0; sep 0.8 and 1.6 at mean 12.0, p1/p2 ahead; sep 1.2 at
means 11.8 and 12.2, p1/p2 ahead. Expected margin = m_cal - sep/2 (exact integers in ns; unrounded). Decision:
  s if expected <= -A, F if expected >= +B, abstain otherwise; A = 150 ns, B = 50 ns (§4).
"""
import hashlib
import json
import sys
from pathlib import Path

A_NS, B_NS, TU_NS, SIM_NS = 150, 50, 20000, 2400
CELLS = ("c1_0", "c1_1")
POINTS = [(0.0, 12.0, None), (0.8, 12.0, "p1"), (0.8, 12.0, "p2"), (1.6, 12.0, "p1"), (1.6, 12.0, "p2"),
          (1.2, 11.8, "p1"), (1.2, 11.8, "p2"), (1.2, 12.2, "p1"), (1.2, 12.2, "p2")]


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dates(sep, mean, order):
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return [mean, mean] if order is None else ([lo, hi] if order == "p1" else [hi, lo])


def decide(e):
    return "s" if e <= -A_NS else ("F" if e >= B_NS else "abstain")


draw_p, root, out_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
draw = json.loads(draw_p.read_text())
cal, rows = [], []
for d in draw["seeds"]:
    seed, helper = d["seed"], d["helper"]
    D = root / f"XOR3_{seed}" / "D"
    seed_reason, files = None, {}
    if not (D / "record.json").exists() or not (D / "prediction.json").exists():
        seed_reason = "stage-D records missing"
    else:
        files = {f: sha(D / f) for f in ("record.json", "prediction.json")}
        pj = json.loads((D / "prediction.json").read_text())
        if pj.get("status") != "done" or pj.get("eligible_K0") is not True:
            seed_reason = f"stage-D prediction status={pj.get('status')!r}, eligible_K0={pj.get('eligible_K0')!r}"
        rec = json.loads((D / "record.json").read_text())
    for c in CELLS:
        m, reason, detail = None, seed_reason, {}
        if reason is None:
            s2 = rec["slots"][2]
            r = [x for x in s2["reads"] if f"c{x['layer']}_{x['index']}" == c]
            if len(r) != 1:
                reason = "no slot-2 read of the cell"
            else:
                r = r[0]
                detail = dict(T_ns=s2["T"], arrivals_ns=r["arrivals"], latch_ns=r["latch"], emission_ns=r["emission"])
                if any(a != s2["T"] + SIM_NS for a in r["arrivals"]) or len(r["arrivals"]) != 2:
                    reason = "slot-2 read is not a two-port read at T+2.4/T+2.4 us"
                elif r["latch"] is None or r["emission"] is None:
                    reason = "slot-2 read is not F (no latch)"
                else:
                    m = s2["T"] + SIM_NS + TU_NS - r["latch"]
        cal.append(dict(seed=seed, helper=helper, cell=c, m_cal_ns=m, no_prediction_reason=reason, stage_d=detail,
                        files_sha256=files))
        for sep, mean, order in POINTS:
            row = dict(seed=seed, helper=helper, cell=c, sep_us=sep, mean_us=mean,
                       order="simultaneous" if order is None else f"{order} ahead",
                       label="mean != 12.0" if mean != 12.0 else "main", dates_p1_p2_us=dates(sep, mean, order),
                       m_cal_ns=m)
            if m is None:
                row.update(expected_margin_ns=None, decision="no prediction", reason=reason)
            else:
                e = m - round(sep * 1000) // 2
                row.update(expected_margin_ns=e, decision=decide(e))
            rows.append(row)
cnt = {k: sum(1 for r in rows if r["decision"] == k) for k in ("F", "s", "abstain", "no prediction")}
out = dict(format="xor-step2-prediction/1", rule=__doc__.split("\n\n", 1)[1].strip(), A_ns=A_NS, B_ns=B_NS,
           draw=dict(file=draw_p.name, sha256=sha(draw_p)), calibration=cal, readings=rows, targeted=len(rows),
           counts=cnt)
out_p.write_bytes(canon(out))
print(len(rows), cnt)
for x in cal:
    print(x["seed"], x["helper"], x["cell"], x["m_cal_ns"], x["no_prediction_reason"] or "")
