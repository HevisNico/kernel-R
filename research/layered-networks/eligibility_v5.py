"""XOR3 eligibility of plan v5 (step 1, items 1 and 2), outside the Lean kernel. Pinned by the v5 freeze (FREEZE_PINS.json).

A declared empirical premise. No silence is ever announced from it. This clause bears on the F reads; the s letters
of the word remain to be tested in the network. (The amendment of 2026-11-29: the minimum over the F reads.
The extension to the test reads, asked for in review, is stricter and changes none of the 44 known statuses.)

Per both cell c1_<i> of an XOR3 instance, from stage D's D/record.json:
1. Reads kept: every read with layer == 1 and index == i that has two non-null arrivals, in slots of kind "lesson"
   and "test". Each must have arrivals == [T + 2400, T + 2400] (T = slot["T"]). A two-port read off that schedule:
   the cell is not measurable, the instance ineligible, the reason written.
2. F = emission not null and latch not null. Emission without latch, or latch without emission: not measurable.
3. margin_ns = min(arrivals) + 20000 - latch, integer ns.
4. Clause: the minimum margin over the kept F reads >= 1580 (inclusive). No two-port F read: ineligible.
   Abnormal word: a two-port s read after a two-port F read, in slot order, within the cell's lesson reads. The cell is
   ineligible whatever its margin, and the row carries anomaly=True (reported loudly, never folded into a count).
5. Published per cell: the first-F margin, the lesson minimum, the overall minimum.
6. XOR3 eligible = eligible_K0 (stage D, the kernel's) and the clause on c1_0 and c1_1 and every inverter latch
   + GUARD <= 10 800 ns (arrival_bound.bound_a: latch <= 10 750).

The frozen variant (PLAN_STEP3.md (iii)): expected margin e = m - 500 sep - K sep^2 (ns, sep in us), K below; F if
e >= +50, s if e <= -150, abstention between. `schedules` and `full_rule` apply it at every possible arrival schedule.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402

THRESHOLD_NS = 1580
STAGE_D_ARRIVAL_NS = 2400
K_VARIANT = 22.362415809996453          # ns/us^2, PLAN_STEP3.md (iii), frozen
F_AT, S_AT = 50, -150                   # the variant's call thresholds (ns)
MAX_SEP_NS = 2400
FEED = {"c1_0": "n1", "c1_1": "n0"}     # xor3.json: c1_0 <- (x0, line 3 = n1), c1_1 <- (line 2 = n0, x1)


class NotMeasurable(Exception):
    pass


def cell_reads(rec, index):
    """The kept two-port reads of cell c1_<index>, in slot order: (kind, slot, T, read)."""
    out = []
    for k, sl in enumerate(rec["slots"]):
        if sl["kind"] not in ("lesson", "test"):
            continue
        for r in sl.get("reads") or []:
            if r["layer"] == 1 and r["index"] == index and None not in r["arrivals"]:
                out.append((sl["kind"], k, sl["T"], r))
    return out


def cell_margins(rec, index):
    """Points 1-5 for one cell: dict(measurable, why, anomaly, reads, first_F_margin_ns, lesson_min_ns, min_ns, ok)."""
    rows, why, codes = [], [], []
    for kind, k, T, r in cell_reads(rec, index):
        if r["arrivals"] != [T + STAGE_D_ARRIVAL_NS, T + STAGE_D_ARRIVAL_NS]:
            why.append(f"slot {k} ({kind}): arrivals {[a - T for a in r['arrivals']]} after T, not [2400, 2400]")
            codes.append("off_schedule")
            continue
        em, la = r["emission"] is not None, r["latch"] is not None
        if em != la:
            why.append(f"slot {k} ({kind}): emission {r['emission']} with latch {r['latch']}")
            codes.append("emission_latch_mismatch")
            continue
        m = min(r["arrivals"]) + int(A.C["tu_ns"]) - r["latch"] if em else None
        rows.append(dict(slot=k, kind=kind, symbol="F" if em else "s", margin_ns=m))
    out = dict(cell=f"c1_{index}", reads=rows, measurable=not why, why=why, codes=sorted(set(codes)), anomaly=False,
               first_F_margin_ns=None, lesson_min_ns=None, min_ns=None, ok=False)
    if why:
        return out
    lesson = [x for x in rows if x["kind"] == "lesson"]
    seen_F = False
    for x in lesson:
        if x["symbol"] == "F":
            seen_F = True
        elif seen_F:
            if not out["anomaly"]:
                out["codes"].append("abnormal_word")
            out["anomaly"] = True
            out["why"].append(f"ABNORMAL WORD: two-port s at slot {x['slot']} after a two-port F in the lesson")
    Fs = [x["margin_ns"] for x in rows if x["symbol"] == "F"]
    lF = [x["margin_ns"] for x in lesson if x["symbol"] == "F"]
    out.update(first_F_margin_ns=lF[0] if lF else None, lesson_min_ns=min(lF) if lF else None,
               min_ns=min(Fs) if Fs else None)
    if not Fs:
        out["why"].append("no two-port F read")
        out["codes"].append("no_two_port_F")
    elif min(Fs) < THRESHOLD_NS:
        out["why"].append(f"minimum F margin {min(Fs)} ns < {THRESHOLD_NS}")
        out["codes"].append("margin_below_1580")
    out["ok"] = not out["why"]
    return out


def xor3_eligibility(rec, pred, gate):
    """Point 6: the instance's eligibility, with every clause and its reason."""
    cells = {c["cell"]: c for c in (cell_margins(rec, i) for i in (0, 1))}
    L = A.inverter_latches(gate)
    a_ok, a_rows = A.bound_a(L)
    why, codes = [], []
    if not pred["eligible_K0"]:
        why.append("not eligible at K0 (stage D)")
        codes.append("eligible_K0_false")
    codes += [f"{c}:{k}" for c, v in cells.items() for k in v["codes"]]
    if not a_ok:
        codes.append("timing_bound")
    why += [f"{c}: {w}" for c, v in cells.items() for w in v["why"]]
    why += [f"{r['inverter']}: latch {float(F(r['latch_ns'])):.2f} ns + {A.GUARD_NS} > {A.LIMIT_NS}" for r in a_rows if r["over"]]
    return dict(eligible=not why, eligible_K0=pred["eligible_K0"], cells=cells, bound_a=a_rows, codes=codes,
                anomaly=any(v["anomaly"] for v in cells.values()), why=why, latches=L)


def variant(m_ns, sep_ns):
    sep = sep_ns / 1000
    e = m_ns - 500 * sep - K_VARIANT * sep * sep
    return e, "F" if e >= F_AT else "s" if e <= S_AT else "abstention"


def letters_over_seps(m_ns, seps_us):
    """The frozen rule as a function of a margin and a list of separations: per separation e and its letter (F, s,
    abstain, or uncovered beyond MAX_SEP_NS), and the announced letter: F if every separation gives F, s if every one
    gives s, otherwise abstain."""
    per = []
    for sep in seps_us:
        sep_ns = round(sep * 1000)
        if sep_ns > MAX_SEP_NS:
            per.append(dict(sep_us=sep, e=None, letter="uncovered"))
            continue
        e, call = variant(m_ns, sep_ns)
        per.append(dict(sep_us=sep, e=e, letter="abstain" if call == "abstention" else call))
    ls = {x["letter"] for x in per}
    return dict(per_sep=per, announced=ls.pop() if ls in ({"F"}, {"s"}) else "abstain")


def schedules(latch_ns, guard=A.GUARD_NS):
    """The possible inverter-port arrivals after T: grid snaps of latch - guard, latch, latch + guard (unrounded)."""
    return sorted({A.arrival_rel(latch_ns + d) for d in (-guard, 0, guard)})


def full_rule(el, margin_key="min_ns"):
    """The full rule on an eligibility result: every possible separation <= 2.4 us and the variant F at each."""
    rows, ok = {}, el["eligible"]
    for c, v in el["cells"].items():
        m = v[margin_key]
        sch = []
        for arr in schedules(el["latches"][FEED[c]]):
            sep = abs(arr - int(A.C["direct_ns"]))
            e, call = variant(m, sep) if m is not None else (None, None)
            sch.append(dict(arrival_ns=arr, sep_ns=sep, e_ns=e, call=call))
            ok = ok and sep <= MAX_SEP_NS and call == "F"
        rows[c] = dict(margin_ns=m, latch_ns=float(el["latches"][FEED[c]]), schedules=sch)
    return dict(ok=ok, cells=rows)


def load(folder):
    f = Path(folder)
    return (json.loads((f / "D" / "record.json").read_text()), json.loads((f / "D" / "prediction.json").read_text()),
            json.loads((f / "inv" / "inverter_gate.json").read_text()))
