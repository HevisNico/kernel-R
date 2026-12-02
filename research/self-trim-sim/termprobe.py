"""Feasibility of a terminal-only self-trim controller (the owner's controller boundary). Development only.

The controller may only send pulses on a cell's declared inputs (each port's pulse, at an amplitude it chooses), read
the cell's FIRE as seen at its terminal, command the two dose levels and the write gates. Internal voltages (u) are
recorded here beside each step for VERIFICATION only; no decision below reads them.

  termprobe.py SPEC SEED OUTDIR NAME GROUPS
      GROUPS = c3_0:1,c2_0:1,c1_0:1+2   (cell:ports read together, i.e. one group per cell)

One session (stage-D deck, the instance's mismatch seed):
  X0 = the crossing amplitude of each group (bisection in log amplitude, read-only probes: gates closed);
  W1 = one nominal write (levels nominal, the group's gates open, pulse at the gate's training amplitude, silent);
  X1; W2 = one nominal write with the pulse at half the training amplitude; X2;
  W3 = one write at k = 1/4 (levels vlo + (vhi - vlo)/4), training amplitude; X3.
OUTDIR/NAME.json: per group the crossings (amplitude bracket), the reads used, and u (verification).
"""
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
sys.path.insert(0, str(HERE))
import spec as specmod  # noqa: E402
import stage_d  # noqa: E402
import deck as deckmod  # noqa: E402

LO, HI, STEPS = 0.1, 8.0, 14


def read_slot(net, amps, writing=(), k=None, levels=None):
    """One slot: pulses on {(cell, port): amplitude}; gates open only on WRITING; levels at vlo + k (vhi - vlo) when k
    is given. Returns ({cell: fired}, u at the slot's setting). A FIRE is the latch's rise through 0.9 V within the
    watch window, as StageDNetwork.drive reads it (the cell's output)."""
    cal = net.cfg["calendar"]
    T = net.next_T
    net.next_T = net.snap(T + net.slot_ns)
    vhi0, vlo0 = levels
    if k is not None:
        net.ses.alter_dc("vhi", vlo0 + k * (vhi0 - vlo0))
    net.ses.run((T - net.ns(cal["gate_lead_tu"])) * 1e-9)
    u = net.measure_u()
    net.gate_ports(set(writing))
    date = net.snap(T + net.delta)
    cells = sorted({c for c, _ in amps})
    for (c, p), a in amps.items():
        net.pulse(c, p, date, a)
    end = (T + net.ns(cal["watch_tu"])) * 1e-9
    live = {f"x{c}.p": c for c in cells}
    fired = {c: False for c in cells}
    while live:
        t = net.ses.run(end, list(live))
        if t >= end - 1e-12:
            break
        for node in list(live):
            if net.ses.last(f"v({node})") > 0.9:
                fired[live.pop(node)] = True
    net.ses.run((net.next_T - net.ns(cal["gate_lead_tu"]) - net.tu_ns) * 1e-9)
    if k is not None:
        net.ses.alter_dc("vhi", vhi0)
    net.gate_ports(set())
    return fired, u


def crossing(net, groups, levels, log):
    """Parallel bisection in log amplitude over [LO, HI] for every group: the bracket (silent lo, firing hi)."""
    br = {c: [math.log(LO), math.log(HI)] for c in groups}
    reads = 0
    for _ in range(STEPS):
        amps = {}
        for c, ports in groups.items():
            a = math.exp(sum(br[c]) / 2)
            for p in ports:
                amps[(c, p)] = a
        fired, u = read_slot(net, amps, levels=levels)
        reads += 1
        for c in groups:
            mid = sum(br[c]) / 2
            br[c][1 if fired[c] else 0] = mid
    log(f"crossing after {reads} reads: " + ", ".join(f"{c} [{math.exp(b[0]):.6f}, {math.exp(b[1]):.6f}]"
                                                      for c, b in br.items()))
    return {c: dict(lo=math.exp(b[0]), hi=math.exp(b[1]), mid=math.exp(sum(b) / 2)) for c, b in br.items()}, reads, u


def main(spec_path, seed, outdir, name, groups_arg):
    s = specmod.load(spec_path)
    cfg, _ = stage_d.config("config_inverter_c5.json")
    groups = {}
    for g in groups_arg.split(","):
        c, ps = g.split(":")
        groups[c] = tuple(int(x) for x in ps.split("+"))
    net = stage_d.StageDNetwork(s, cfg, Path(outdir) / name, int(seed))
    vhi0 = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", net.text).group(1))
    vlo0 = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", net.text).group(1))
    levels = (vhi0, vlo0)
    amp_train = {c: cfg["stimulus"]["amp"][net.gate_of(c)] for c in groups}
    writing = {(c, p) for c, ps in groups.items() for p in ps}
    steps, total = [], 0

    def write(tag, scale, k):
        fired, u = read_slot(net, {(c, p): amp_train[c] * scale for c, ps in groups.items() for p in ps},
                             writing=writing, k=k, levels=levels)
        steps.append(dict(step=tag, kind="write", amp_scale=scale, k=k, fired=fired, u=u))
        print(tag, "fired", fired, flush=True)

    for tag, wr in (("X0", None), ("W1", (1.0, None)), ("X1", None), ("W2", (0.5, None)), ("X2", None),
                    ("W3", (1.0, 0.25)), ("X3", None)):
        if wr is None:
            x, n, u = crossing(net, groups, levels, lambda m: print(tag, m, flush=True))
            total += n
            steps.append(dict(step=tag, kind="crossing", crossing=x, reads=n, u=u))
        else:
            write(tag, *wr)
            total += 1
    net.ses.run((net.next_T - net.ns(cfg["calendar"]["gate_lead_tu"])) * 1e-9)
    u_end = net.measure_u()
    net.ses.close()
    res = dict(spec=s["tag"], seed=int(seed), groups={c: list(p) for c, p in groups.items()}, amp_train=amp_train,
               bisection=dict(lo=LO, hi=HI, steps=STEPS), steps=steps, u_end=u_end, slots=total)
    Path(outdir, f"{name}.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
