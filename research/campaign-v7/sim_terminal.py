"""Campaign v7: the controller's Terminal on a simulated network (instrument.CalNetwork: stage_d.StageDNetwork, or the
noise tree's noise3.Net3). The only module that touches the simulator on the controller's behalf.

One slot (research/self-trim-sim termprobe.read_slot at e7b3e182): the run to T - gate_lead; vhi set to
vlo + k (vhi - vlo) when k != 1; the idis gates of the open ports opened (every other gate closed); one ideal pulse per
probed port at T + delta, at the controller's amplitude; each probed cell's latch watched through 0.9 V up to
T + watch; the run to the end of the slot; vhi restored, every gate closed. The slots are NOT appended to net.slots: the
network's own record (and stage D's u0, the first training slot) starts after them.

VERIFICATION ONLY: u of every used port is measured before and after each slot and appended to `verification`, which
the controller never sees (controller.ControllerView). An arm whose gates are not applied (SHAM) receives the same
commands; the gates stay closed and `verification` says so.
"""
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import controller as C  # noqa: E402

ARMS = ("selftrim", "sham")


def levels(text):
    vhi = float(re.search(r"(?m)^\.param .*\bvhi=(\S+)", text).group(1))
    vlo = float(re.search(r"(?m)^\.param .*\bvlo=(\S+)", text).group(1))
    return vhi, vlo


class NetTerminal(C.Terminal):
    """A Terminal on one network session. FACTORY: () -> a new network from the preset (a calibration terminal resets by
    making a new session); NET: a network just built by the frozen code (a trim session: its reset is the preset that
    the construction made, so only the first reset is allowed)."""

    def __init__(self, arm, factory=None, net=None):
        super().__init__()
        if arm not in ARMS:
            raise ValueError(f"arm {arm!r}")
        if (factory is None) == (net is None):
            raise ValueError("one of factory or net")
        self.arm, self.factory, self.net = arm, factory, net
        self.sessions = 0

    def _reset(self):
        if self.factory is not None:
            if self.net is not None:
                self.net.ses.close()
            self.net = self.factory()
        elif self.sessions or self.net.slots:
            raise RuntimeError("a trim session's network can be reset only once, at its construction")
        self.sessions += 1
        self.vhi0, self.vlo0 = levels(self.net.text)
        self.verification.append(dict(event="preset", session=self.sessions, levels=dict(vhi=self.vhi0, vlo=self.vlo0)))

    def close(self):
        if self.factory is not None and self.net is not None:
            self.net.ses.close()

    def _slot(self, k, open_ports, amps):
        net, cal = self.net, self.net.cfg["calendar"]
        T = net.next_T
        net.next_T = net.snap(T + net.slot_ns)
        if k != 1.0:
            net.ses.alter_dc("vhi", self.vlo0 + k * (self.vhi0 - self.vlo0))
        net.ses.run((T - net.ns(cal["gate_lead_tu"])) * 1e-9)
        u0 = net.measure_u()
        applied = set(open_ports) if self.arm == "selftrim" else set()
        net.gate_ports(applied)
        date = net.snap(T + net.delta)
        cells = sorted({c for c, _ in amps})
        for (c, p), a in sorted(amps.items()):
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
        if k != 1.0:
            net.ses.alter_dc("vhi", self.vhi0)
        net.gate_ports(set())
        u1 = net.measure_u()
        self.verification.append(dict(event="slot", T_ns=T, end_ns=net.next_T, k=k, gates_commanded=sorted(C.port_key(*x) for x in open_ports),
                                      gates_applied=sorted(C.port_key(*x) for x in applied), u_before=u0, u_after=u1))
        return fired
