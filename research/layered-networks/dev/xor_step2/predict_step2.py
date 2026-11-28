"""XOR step 2: the sealed prediction (PLAN_STEP2.md §2–§6, research/xor-step1 at 37e0f03d). Development only.

  predict_step2.py DRAW_STEP2.json INST_ROOT D_TIMING.json PREDICTION_STEP2.json

INST_ROOT/XOR3_<seed>/D/{record.json, prediction.json} are the helpers' stage-D records, verified by sha256 beforehand.
D_TIMING.json lists every stage-D ATTEMPT reported by the helpers (the owner's decisions of 2026-11-28: 7200 s of wall
time from the start of stage D, as campaign_template.json "D": 7200 at 5d02acce, not raised; one entry per attempt):
  {"format": "xor-step2-timing/2", "limit_s": 7200,
   "attempts": [{"seed": S, "machine": "Hn", "attempt": k, "official": true|false,
                 "d_start_utc": "YYYY-MM-DDTHH:MM:SSZ", "d_end_utc": "...Z" or null,
                 "cause": "done" | "timeout" | "interrupted" | "failed" | ... | null, "source": "<the helper's report>"}]}
Every attempt is published (PREDICTION_STEP2.json `attempts`); only the OFFICIAL attempt of a seed is used.
  - Each seed has at most one official attempt (else the script stops). A seed with no official attempt is PENDING: the
    script stops and lists it, since every one of the 180 decisions must be sealed.
  - INST_ROOT/XOR3_<seed>/D holds the official attempt's records. Records present for a seed with no attempt at all
    stop the script.
  - The deadline is checked on the official attempt alone; times of different attempts or machines are never added.
    Reason for the official attempt, in this order:
      "timeout"               if d_end_utc - d_start_utc > limit_s, or the reported cause is "timeout";
      "interrupted"           if the reported cause is "interrupted" (a documented cut);
      "deadline unverifiable" if d_end_utc is null (an unknown end alone does not prove a timeout).
    Exactly limit_s is within. Any of these gives "no prediction" for the seed's 18 readings.

For each of the 10 seeds and each `both` cell (c1_0, c1_1):
  - The GLOBAL stage-D status is record.json's `status`, which stage_d.py copies into prediction.json. Both files are read
    and must agree; if they disagree the script stops with an error. A single scan's message is never used.
  - "no prediction" (§5: a reading that did not occur), for both cells of the seed, with its reason, in this order:
    the official attempt's "timeout" / "interrupted" / "deadline unverifiable" (with or without records), then
    "stage-D records missing", "stage D failed: <status>", or "eligible_K0 false".
  - m_cal = (first arrival + 20 us) - latch, in integer ns, from stage D's slot-2 read of the cell (the third read).
    The read must be a two-port read at T + 2.4/2.4 us, and it must be F (a latch and an emission). Otherwise m_cal is
    undefined and the cell is "no prediction", with reason "slot 2 missing", "no slot-2 read of the cell", "slot-2 read
    is not a two-port read at T+2.4/T+2.4 us" or "slot-2 read is not F (no latch)".
  - DIAGNOSTIC ONLY: for a seed with any of the reasons above, a usable slot-2 latch
    (from a record that exists, even one completed after the deadline) is still measured and
    kept as `m_cal_diagnostic_ns`. It issues no call and enters no count. It tells "measurement absent" apart from
    "measurement present, seed not admissible".
For each cell, 9 targeted readings (§3): sep 0 at mean 12.0; sep 0.8 and 1.6 at mean 12.0, p1/p2 ahead; sep 1.2 at
means 11.8 and 12.2, p1/p2 ahead. Expected margin = m_cal - sep/2 (exact integers in ns; unrounded). Decision:
  s if expected <= -A, F if expected >= +B, abstain otherwise; A = 150 ns, B = 50 ns (§4).
"""
from datetime import datetime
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


draw_p, root, timing_p, out_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
draw = json.loads(draw_p.read_text())
timing = json.loads(timing_p.read_text())
assert timing.get("format") == "xor-step2-timing/2", timing.get("format")
LIMIT_S = timing["limit_s"]
assert LIMIT_S == 7200, LIMIT_S
ATT = timing["attempts"]


def utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def official(seed):
    """(official attempt or None, wall_s or None, reason or None) for a seed, from D_TIMING.json."""
    off = [a for a in ATT if a["seed"] == seed and a["official"] is True]
    if len(off) > 1:
        sys.exit(f"ERROR: seed {seed}: {len(off)} official attempts in {timing_p.name}")
    if not off:
        return None, None, None
    a = off[0]
    wall = None if a.get("d_end_utc") is None else (utc(a["d_end_utc"]) - utc(a["d_start_utc"])).total_seconds()
    if (wall is not None and wall > LIMIT_S) or a.get("cause") == "timeout":
        return a, wall, "timeout"
    if a.get("cause") == "interrupted":
        return a, wall, "interrupted"
    if wall is None:
        return a, wall, "deadline unverifiable"
    return a, wall, None


def slot2(rec, c):
    """(m_cal_ns or None, reason or None, detail) from stage D's third read (slot 2) of cell c."""
    slots = rec.get("slots") or []
    if len(slots) < 3:
        return None, "slot 2 missing", {}
    s2 = slots[2]
    r = [x for x in s2["reads"] if f"c{x['layer']}_{x['index']}" == c]
    if len(r) != 1:
        return None, "no slot-2 read of the cell", {}
    r = r[0]
    detail = dict(T_ns=s2["T"], arrivals_ns=r["arrivals"], latch_ns=r["latch"], emission_ns=r["emission"])
    if len(r["arrivals"]) != 2 or any(a != s2["T"] + SIM_NS for a in r["arrivals"]):
        return None, "slot-2 read is not a two-port read at T+2.4/T+2.4 us", detail
    if r["latch"] is None or r["emission"] is None:
        return None, "slot-2 read is not F (no latch)", detail
    return s2["T"] + SIM_NS + TU_NS - r["latch"], None, detail


cal, rows, pending = [], [], []
for d in draw["seeds"]:
    seed, helper = d["seed"], d["helper"]
    D = root / f"XOR3_{seed}" / "D"
    seed_reason, files, rec, status = None, {}, None, None
    have = (D / "record.json").exists() and (D / "prediction.json").exists()
    tent, wall, treason = official(seed)
    if tent is None:
        if have and not any(a["seed"] == seed for a in ATT):
            sys.exit(f"ERROR: seed {seed}: stage-D records present but no attempt in {timing_p.name}")
        pending.append(seed)
        continue
    helper = tent["machine"]
    if not have:
        seed_reason = treason or "stage-D records missing"
    else:
        files = {f: sha(D / f) for f in ("record.json", "prediction.json")}
        pj = json.loads((D / "prediction.json").read_text())
        rec = json.loads((D / "record.json").read_text())
        status = rec.get("status")
        if status != pj.get("status"):
            sys.exit(f"ERROR: seed {seed}: record.json status {status!r} != prediction.json status {pj.get('status')!r}")
        if treason:
            seed_reason = treason
        elif status != "done":
            seed_reason = f"stage D failed: {status}"
        elif pj.get("eligible_K0") is not True:
            seed_reason = "eligible_K0 false"
    for c in CELLS:
        m, m_diag, reason, detail = None, None, seed_reason, {}
        if rec is not None:
            mm, creason, detail = slot2(rec, c)
            if seed_reason is None:
                m, reason = mm, creason
            else:
                m_diag = mm
        cal.append(dict(seed=seed, helper=helper, cell=c, stage_d_status=status, drawn_helper=d["helper"], official_attempt=tent,
                        stage_d_wall_s=wall, deadline_reason=treason, m_cal_ns=m, no_prediction_reason=reason,
                        m_cal_diagnostic_ns=m_diag, stage_d=detail, files_sha256=files))
        for sep, mean, order in POINTS:
            row = dict(seed=seed, helper=helper, cell=c, sep_us=sep, mean_us=mean,
                       order="simultaneous" if order is None else f"{order} ahead",
                       label="mean != 12.0" if mean != 12.0 else "main", dates_p1_p2_us=dates(sep, mean, order),
                       m_cal_ns=m)
            if m is None:
                row.update(expected_margin_ns=None, decision="no prediction", category="did not occur", reason=reason)
                if m_diag is not None:
                    row["m_cal_diagnostic_ns"] = m_diag
            else:
                e = m - round(sep * 1000) // 2
                row.update(expected_margin_ns=e, decision=decide(e))
            rows.append(row)
if pending:
    sys.exit(f"ERROR: PENDING seeds (no official attempt): {pending}. Nothing written; every decision must be sealed.")
cnt = {k: sum(1 for r in rows if r["decision"] == k) for k in ("F", "s", "abstain", "no prediction")}
out = dict(format="xor-step2-prediction/1", rule=__doc__.split("\n\n", 1)[1].strip(), A_ns=A_NS, B_ns=B_NS,
           draw=dict(file=draw_p.name, sha256=sha(draw_p)), timing=dict(file=timing_p.name, sha256=sha(timing_p),
                                                                       limit_s=LIMIT_S), attempts=ATT, calibration=cal, readings=rows, targeted=len(rows),
           counts=cnt)
out_p.write_bytes(canon(out))
print(len(rows), cnt)
for x in cal:
    print(x["seed"], x["helper"], x["cell"], "m_cal", x["m_cal_ns"], "|", x["no_prediction_reason"] or "-",
          "| diagnostic", x["m_cal_diagnostic_ns"], "| machine", x["helper"], "| wall_s", x["stage_d_wall_s"])
