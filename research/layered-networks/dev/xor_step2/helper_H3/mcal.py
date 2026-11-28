"""m_cal per XOR3 cell (PLAN_STEP2.md §2): (2.4 us + 20 us) - (stage-D latch of the third read, from slot 2's T), in ns.
Undefined if the slot-2 read of the cell is not a two-port read or is not F (no latch)."""
import json, sys
for f in sys.argv[1:]:
    r = json.load(open(f))
    s = r["slots"][2]
    out = dict(record=f, seed=r["seed"], status=r["status"], slot2_kind=s["kind"], slot2_T=s["T"])
    for c in ("c1_0", "c1_1"):
        k, i = (int(x) for x in c[1:].split("_"))
        rd = [x for x in s["reads"] if x["layer"] == k and x["index"] == i]
        if len(rd) != 1:
            out[c] = dict(m_cal="undefined", why="no slot-2 read"); continue
        rd = rd[0]
        two = all(a is not None for a in rd["arrivals"]) and len(rd["arrivals"]) == 2
        rel = [None if a is None else a - s["T"] for a in rd["arrivals"]]
        if not two:
            out[c] = dict(m_cal="undefined", why="not a two-port read", arrivals_from_T_ns=rel); continue
        if rd["latch"] is None:
            out[c] = dict(m_cal="undefined", why="not F (no latch)", arrivals_from_T_ns=rel); continue
        lt = rd["latch"] - s["T"]
        out[c] = dict(m_cal=22400 - lt, latch_from_T_ns=lt, arrivals_from_T_ns=rel, symbol="F")
    print(json.dumps(out))
