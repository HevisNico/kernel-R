"""XOR step 3: the sealed predictions (PLAN_STEP3.md, approved, public at 5edd3367; draw at 8da07aff). Development only.

  predict_step3.py DRAW_STEP3.json INST_ROOT D_TIMING.json PREDICTION_STEP3.json

INST_ROOT/XOR3_<seed>/D/{record.json, prediction.json[, fit_d.json]} are the official stage-D records (solo disabled),
verified by sha256 beforehand. D_TIMING.json lists every stage-D attempt (PLAN §7):
  {"format": "xor-step3-timing/1", "limit_s": 7200,
   "attempts": [{"seed": S, "machine": "Hn", "attempt": k, "official": true|false, "d_start_utc": "...Z",
                 "d_end_utc": "...Z" or null, "cause": "done"|"timeout"|"interrupted"|"failed"|..., "source": "..."}]}
  - At most one official attempt per seed (else stop). A seed with no attempt at all is PENDING: stop, nothing written.
  - The official attempt's outcome: "timeout" if its wall time > limit_s or its cause is "timeout"; "interrupted" if its
    cause is "interrupted"; "deadline unverifiable" if d_end_utc is null. Each makes the seed "not calibrated".
All 40 targeted cells (20 seeds x c1_0, c1_1) stay in the file. A cell has a prediction only if it has a MEASURABLE
MARGIN (PLAN §2): an official calibration finished within the deadline, status "done", whose slot-2 read of the cell is
a two-port read at T + 2.4 / 2.4 us with emission F and a recorded, finite latch. m_cal = (first arrival + 20 us) -
latch, integer ns; positive, zero or negative are admissible. Otherwise every reading of the cell is "no prediction",
with its reason (a cell whose third read is not F, need = 3, is "no prediction"; its observed symbols are reported
apart, never scored). K0 (secondary) = prediction.json eligible_K0 is true (the freeze's constant D4, solo disabled).
Readings per cell (27): the zero-separation control (12.0 / 12.0 us); the main grid at mean 12.0 us, separations 0.8,
1.6, ..., 9.6 us, both orders (24; range "main" for 0.8-1.6, "widened" for 2.4-9.6); the complement at 11.2 / 13.2 us
and 13.2 / 11.2 us (separation 2.0, mean 12.2; PLAN §10). "p1 ahead" = port 1 at the earlier date.
Three predictors on every non-zero reading, on unrounded values, thresholds A = 150, B = 50 ns; the mean does not enter:
  always_F: F;  original: e = m_cal - 500*sep;  variant: e = m_cal - 500*sep - K*sep^2, K = 22.362415809996453 (literal,
  copied from the 2b seal, never recomputed).  call = s if e <= -A, F if e >= +B, abstain otherwise.
"""
from datetime import datetime
import hashlib
import json
import sys
from pathlib import Path

A_NS, B_NS, TU_NS, SIM_NS = 150, 50, 20000, 2400
K = 22.362415809996453
CELLS = ("c1_0", "c1_1")
SEPS = [round(0.8 * i, 1) for i in range(1, 13)]


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dates(sep, mean, order):
    lo, hi = round(mean - sep / 2, 6), round(mean + sep / 2, 6)
    return [mean, mean] if order is None else ([lo, hi] if order == "p1 ahead" else [hi, lo])


def call(e):
    return "s" if e <= -A_NS else ("F" if e >= B_NS else "abstain")


def utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def slot2(rec, c):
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
    if r["emission"] is None or r["latch"] is None:
        return None, "slot-2 read is not F (third read not F; need = 3 or no latch)", detail
    return s2["T"] + SIM_NS + TU_NS - r["latch"], None, detail


def main():
    draw_p, root, timing_p, out_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    draw = json.loads(draw_p.read_text())
    assert draw["format"] == "xor-step3-draw/1" and len(draw["seeds"]) == 20
    timing = json.loads(timing_p.read_text())
    assert timing.get("format") == "xor-step3-timing/1" and timing["limit_s"] == 7200
    ATT = timing["attempts"]

    def official(seed):
        off = [a for a in ATT if a["seed"] == seed and a["official"] is True]
        if len(off) > 1:
            sys.exit(f"ERROR: seed {seed}: {len(off)} official attempts")
        if not off:
            return None, None, None
        a = off[0]
        wall = None if a.get("d_end_utc") is None else (utc(a["d_end_utc"]) - utc(a["d_start_utc"])).total_seconds()
        if (wall is not None and wall > timing["limit_s"]) or a.get("cause") == "timeout":
            return a, wall, "not calibrated: timeout"
        if a.get("cause") == "interrupted":
            return a, wall, "not calibrated: interrupted"
        if wall is None:
            return a, wall, "not calibrated: deadline unverifiable"
        return a, wall, None

    cal, rows, ctrl, comp, pending = [], [], [], [], []
    for d in draw["seeds"]:
        seed = d["seed"]
        if not any(a["seed"] == seed for a in ATT):
            pending.append(seed)
            continue
        Dd = root / f"XOR3_{seed}" / "D"
        tent, wall, treason = official(seed)
        have = (Dd / "record.json").exists() and (Dd / "prediction.json").exists()
        rec = pj = fitd = None
        files, status, k0 = {}, None, None
        seed_reason = treason
        if tent is None:
            seed_reason = "not calibrated: no official attempt"
        if have:
            files = {f: sha(Dd / f) for f in ("record.json", "prediction.json", "fit_d.json") if (Dd / f).exists()}
            rec, pj = json.loads((Dd / "record.json").read_text()), json.loads((Dd / "prediction.json").read_text())
            if (Dd / "fit_d.json").exists():
                fitd = json.loads((Dd / "fit_d.json").read_text())
            status = rec.get("status")
            if status != pj.get("status"):
                sys.exit(f"ERROR: seed {seed}: record.json status {status!r} != prediction.json {pj.get('status')!r}")
            k0 = pj.get("eligible_K0") is True
            if seed_reason is None and status != "done":
                seed_reason = f"stage D failed: {status}"
        elif seed_reason is None:
            seed_reason = "stage-D records missing"
        for c in CELLS:
            m, reason, detail, need = None, seed_reason, {}, None
            if fitd:
                cc = [x for x in fitd.get("cells", []) if x.get("cell") == c]
                need = cc[0].get("need") if cc else None
            if rec is not None and seed_reason is None:
                m, reason, detail = slot2(rec, c)
            analyses = [] if m is None else (["primary", "secondary"] if k0 else ["primary"])
            cal.append(dict(seed=seed, cell=c, drawn_helper=d["helper"], machine=None if tent is None else tent["machine"],
                            official_attempt=tent, stage_d_wall_s=wall, stage_d_status=status, eligible_K0=k0,
                            need=need, m_cal_ns=m, no_prediction_reason=None if m is not None else reason,
                            analyses=analyses, stage_d=detail, files_sha256=files))
            base = dict(seed=seed, cell=c, m_cal_ns=m, analyses=analyses, eligible_K0=k0)

            def reading(sep, mean, order, part, rng):
                r = dict(base, part=part, range=rng, sep_us=sep, mean_us=mean, order=order,
                         dates_p1_p2_us=dates(sep, mean, order))
                if part == "complement":
                    r["network_order"] = (c == "c1_0" and order == "p1 ahead") or (c == "c1_1" and order == "p2 ahead")
                    r["observed_in_network"] = c == "c1_1" and order == "p2 ahead"
                if m is None:
                    r.update(decision="no prediction", reason=reason)
                else:
                    eo = m - 500 * sep
                    ev = eo - K * sep * sep
                    r.update(always_F="F", original=dict(expected_margin_ns=eo, call=call(eo)),
                             variant=dict(expected_margin_ns=ev, call=call(ev)))
                return r

            ctrl.append(dict(base, part="control", sep_us=0.0, mean_us=12.0, order="simultaneous",
                             dates_p1_p2_us=[12.0, 12.0], expected_symbol=None if m is None else "F",
                             expected_delay_from_first_arrival_ns=None if m is None else TU_NS - m,
                             reason=None if m is not None else reason))
            for sep in SEPS:
                for o in ("p1 ahead", "p2 ahead"):
                    rows.append(reading(sep, 12.0, o, "main", "main" if sep <= 1.6 else "widened"))
            for o in ("p1 ahead", "p2 ahead"):
                comp.append(reading(2.0, 12.2, o, "complement", "complement"))
    if pending:
        sys.exit(f"ERROR: PENDING seeds (no attempt at all): {pending}. Nothing written.")
    assert len(rows) == 960 and len(ctrl) == 40 and len(comp) == 80

    def counts(rs):
        out = {}
        for p in ("always_F", "original", "variant"):
            c = {}
            for r in rs:
                k = r["decision"] if "decision" in r else ("F" if p == "always_F" else r[p]["call"])
                c[k] = c.get(k, 0) + 1
            out[p] = c
        return out

    out = dict(format="xor-step3-prediction/1", rule=__doc__.split("\n\n", 1)[1].strip(), A_ns=A_NS, B_ns=B_NS,
               k_ns_per_us2=K, draw=dict(file=draw_p.name, sha256=sha(draw_p)),
               timing=dict(file=timing_p.name, sha256=sha(timing_p), limit_s=timing["limit_s"]), attempts=ATT,
               calibration=cal, control=ctrl, readings=rows, complement=comp,
               targeted=dict(main_nonzero=len(rows), control=len(ctrl), complement=len(comp)),
               counts=dict(main=counts(rows), complement=counts(comp)),
               cells=dict(targeted=len(cal), measurable=sum(1 for x in cal if x["m_cal_ns"] is not None),
                          k0_measurable=sum(1 for x in cal if "secondary" in x["analyses"])))
    out_p.write_bytes(canon(out))
    print("cells", out["cells"], "| targeted", out["targeted"])
    print("main", json.dumps(out["counts"]["main"]))
    print("complement", json.dumps(out["counts"]["complement"]))


if __name__ == "__main__":
    main()
