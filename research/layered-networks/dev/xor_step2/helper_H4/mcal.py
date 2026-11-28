"""mcal.py RECORD.json [RECORD.json ...] : m_cal per two-port XOR3 cell (PLAN_STEP2.md §2).
m_cal = (2.4 us + 20 us) - (stage-D latch of the third read, from slot 2's T), in ns. Slot 2 = the third lesson slot.
Undefined if the slot-2 read is not a two-port read, or is not F (no emission)."""
import json
import sys

out = []
for path in sys.argv[1:]:
    rec = json.load(open(path))
    lessons = [s for s in rec["slots"] if s["kind"] == "lesson"]
    s2 = lessons[2]
    T = s2["T"]
    for c in ("c1_0", "c1_1"):
        k, i = (int(x) for x in c[1:].split("_"))
        r = [x for x in s2["reads"] if x["layer"] == k and x["index"] == i]
        row = dict(seed=rec["seed"], status=rec["status"], cell=c, slot2_T=T)
        if len(r) != 1:
            row.update(m_cal="undefined", why="no slot-2 read")
        else:
            r = r[0]
            two = all(a is not None for a in r["arrivals"]) and len(r["arrivals"]) == 2
            F = r["emission"] is not None and r["latch"] is not None
            row.update(arrivals_from_T=[None if a is None else a - T for a in r["arrivals"]],
                       latch_from_T=None if r["latch"] is None else r["latch"] - T, symbol="F" if F else "s")
            if not two:
                row.update(m_cal="undefined", why="not a two-port read")
            elif not F:
                row.update(m_cal="undefined", why="slot-2 read is not F")
            else:
                row.update(m_cal=(2400 + 20000) - (r["latch"] - T))
        out.append(row)
print(json.dumps(out, indent=1))
