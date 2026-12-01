"""Timing bounds of the first-layer two-port reads (plan v5, step 1, items 3, 4, 6 and 7). Pinned by the v5 freeze (FREEZE_PINS.json).

Exact arithmetic (fractions.Fraction) throughout; no float enters a decision.

The inverter latch (bound (a), ex ante). inv/inverter_gate.json -> inverters.n<j>.measures.K0.emit is the inverter
stage's measured latch delay after the slot's start T, in tu, as an exact fraction. latch_ns = emit * tu (20 us),
UNROUNDED. The instance is ineligible if any inverter has latch + GUARD > LIMIT (latch > 10 750 ns).

The network convention (run.py, reproduced here, not imported):
- run.py:181  lt = round(latch * 1e9): the network latch in integer ns;
- run.py:182  launch = snap(lt + delta) - delta, so the routed arrival is snap(lt + delta) (run.py:143);
- run.py:70   snap(t) = the least grid instant >= t (integer ceiling, inclusive), grid noise_step_s = 400 ns at offset
  snap_offset_s; T is itself on that grid (run.py:63, 121), so relative to T the grid is every 400 ns.
So the inverter-port arrival after T is arrival_rel(x) = 400 * ceil((x + delta) / 400), delta = 2 400 ns.
The direct ports arrive at T + emit_early + delta = T + 11 200 ns.

The sealed range of a port (item 4). For an inverter port: the grid instants arrival_rel(latch - GUARD) and
arrival_rel(latch + GUARD), one or two distinct instants. For a direct port: {11 200}.

The announced letter (items 4 and 5) comes from a letter rule applied to every combination of the read's sealed
instants. The same answer everywhere: that letter, and every instant stays sealed. Different answers: abstention.
The letter rule itself depends on the first-F margin clause (items 1 and 2), not decided yet: `announce` takes it as
an argument and nothing here supplies one.

Bound (b) (item 6), after the fact, from the network ARRIVAL DATES only: every arrival of a first-layer read of the
record, relative to its slot's T, against its sealed range. Any arrival outside: "premise violated, not counted".
`check_record` reads no symbol; `symbols` (item 7, the second column) is separate and is called after it.
"""
from fractions import Fraction as F
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUARD_NS = F(50)          # fixed by the step-0 rule: max(50, 5 x 5.9 ns) = 50 ns, frozen
LIMIT_NS = F(10800)       # bound (a): latch + GUARD <= LIMIT


def constants(cfg=None):
    """tu, grid, delta, direct arrival (ns, exact) from config.json, as run.py and spec.timing derive them."""
    cfg = cfg or json.loads((HERE / "config.json").read_text())
    st, tm = cfg["stimulus"], cfg["timing"]
    tu = F(str(st["tu_s"])) * 10 ** 9
    grid = F(str(st["noise_step_s"])) * 10 ** 9
    delta = F(str(tm["delta"])) * tu
    direct = F(str(tm["emit_early"])) * tu + delta
    for x in (tu, grid, delta, direct):
        assert x.denominator == 1, x
    return dict(tu_ns=tu, grid_ns=grid, delta_ns=delta, direct_ns=direct)


C = constants()


def arrival_rel(latch_ns, c=C):
    """The inverter-port arrival after T for an inverter latch at latch_ns after T (exact; inclusive ceiling)."""
    x = F(latch_ns) + c["delta_ns"]
    return int(c["grid_ns"] * math.ceil(x / c["grid_ns"]))


def inverter_latches(gate, c=C):
    """{n<j>: latch after T in ns, exact} from an inverter_gate.json object."""
    out = {}
    for n, v in sorted(gate["inverters"].items()):
        emit = (v.get("measures") or {}).get("K0", {}).get("emit")
        if emit is None:
            raise ValueError(f"{n}: no measures.K0.emit")
        out[n] = F(emit) * c["tu_ns"]
    return out


def bound_a(latches, guard=GUARD_NS, limit=LIMIT_NS):
    """(eligible, rows): ineligible if any latch + guard > limit."""
    rows = [dict(inverter=n, latch_ns=str(l), latch_plus_guard_ns=str(l + guard), over=l + guard > limit)
            for n, l in sorted(latches.items())]
    return not any(r["over"] for r in rows), rows


def port_range(latch_ns, guard=GUARD_NS, c=C):
    return sorted({arrival_rel(latch_ns - guard, c), arrival_rel(latch_ns + guard, c)})


def first_layer_ranges(s, latches, guard=GUARD_NS, c=C):
    """{cell: [range of port 1, range of port 2]} for the first-layer cells; a port with no source gets None.
    Line j < m is the direct rail of input j, line m + j the inverter n<j> (spec.rails, run.py:155-160)."""
    m, out = s["m"], {}
    for i, n in enumerate(s["layers"][0]):
        rs = []
        for a in range(2):
            j = n["source"][a]
            if j is None:
                rs.append(None)
            elif j < m or not s["front"]:
                rs.append([int(c["direct_ns"])])
            else:
                rs.append(port_range(latches[f"n{j - m}"], guard, c))
        out[f"c1_{i}"] = rs
    return out


def near_step(latches, guard=GUARD_NS, c=C):
    """Inverters whose latch + delta lies within guard of a grid step: their sealed range has two instants."""
    return sorted(n for n, l in latches.items() if len(port_range(l, guard, c)) > 1)


def announce(ranges, rule):
    """The announced letter of a two-port read from its sealed per-port ranges and a letter rule
    rule((arrival_port1, arrival_port2)) -> 'F' | 's' | 'abstention'. Every combination is evaluated."""
    p1, p2 = (r if r is not None else [None] for r in ranges)
    answers = {rule((a, b)) for a in p1 for b in p2}
    return answers.pop() if len(answers) == 1 else "abstention"


def check_record(rec, ranges):
    """Bound (b): every first-layer arrival of a network record (noisy_record.json) against its sealed range.
    Reads only slot dates and arrival dates; no symbol, no latch of a cell."""
    rows, skew = [], []
    for k, sl in enumerate(rec["slots"]):
        T = sl["T"]
        for r in sl["reads"]:
            if r["layer"] != 1:
                continue
            cell = f"c1_{r['index']}"
            for a in range(2):
                if r["arrivals"][a] is None:
                    continue
                rel = r["arrivals"][a] - T
                if sl["kind"] == "skew":       # the shift slots: both ports driven at designed dates, no routing
                    skew.append(dict(slot=k, cell=cell, port=a + 1, observed_rel_ns=rel))
                    continue
                if sl["kind"] not in ("lesson", "test"):
                    raise ValueError(f"slot {k}: unknown kind {sl['kind']!r}")
                sealed = ranges[cell][a]
                rows.append(dict(slot=k, kind=sl["kind"], T=T, cell=cell, port=a + 1, observed_rel_ns=rel,
                                 sealed_ns=sealed, in_range=sealed is not None and rel in sealed))
    return dict(premise_violated=any(not x["in_range"] for x in rows), arrivals=len(rows),
                outside=[x for x in rows if not x["in_range"]], rows=rows, skew_not_checked=skew)


def inverter_latch_gaps(rec, latches):
    """Per slot and inverter that fired: network latch after T (integer ns) minus the pre-network latch (exact)."""
    rows = []
    for k, sl in enumerate(rec["slots"]):
        for j, v in enumerate(sl.get("inv") or []):
            if v.get("latch") is not None:
                net = v["latch"] - sl["T"]
                rows.append(dict(slot=k, inverter=f"n{j}", network_ns=net, pre_ns=str(latches[f"n{j}"]),
                                 gap_ns=str(net - latches[f"n{j}"])))
    return rows


def symbols(rec, sealed_words):
    """Item 7, second column, after check_record: per lesson read, the observed letter (F if emitted, else s) and the
    sealed word's letter at the same (layer, cell, group, round). matches is None when there is no sealed word (no
    prediction); a round past the end of the sealed word has sealed None and matches False (an extra letter)."""
    rows = []
    for x in rec["lessons"]:
        sl = rec["slots"][x["slot"]]
        r = next(r for r in sl["reads"] if r["layer"] == x["layer"] and r["index"] == x["cell"])
        obs = "F" if r["emission"] is not None else "s"
        w = sealed_words.get(f"{x['layer']}/{x['cell']}/{x['group']}")
        exp = w[x["round"]] if w is not None and x["round"] < len(w) else None
        rows.append(dict(slot=x["slot"], layer=x["layer"], cell=x["cell"], group=x["group"], round=x["round"],
                         observed=obs, sealed=exp, matches=None if w is None else exp == obs))
    return rows
