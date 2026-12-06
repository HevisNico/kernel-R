"""Campaign v7 tests: a fake network behind the Terminal (no simulator).

Each group (cell, ports) has a crossing amplitude X = X0 exp(-step w), w its accumulated dose in steps; a probe fires
the cell when the group's amplitude reaches X (a both group needs both ports at that amplitude). A write at levels k
on an open group adds dose(k) = a k + b steps (a + b = 1); its pulse fires the cell if it reaches X (no write then).
The fake writes the hidden w to its verification records only.
"""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import controller as C  # noqa: E402


class FakeNet(C.Terminal):
    def __init__(self, groups, step=0.35, a=1.05, b=-0.05, apply_gates=True):
        """GROUPS: {(cell, ports_tuple): X0}."""
        super().__init__()
        self.groups = dict(groups)
        self.step, self.a, self.b = step, a, b
        self.apply_gates = apply_gates
        self.w = {}
        self.resets = 0

    def _reset(self):
        self.w = {g: 0.0 for g in self.groups}
        self.resets += 1

    def X(self, g):
        return self.groups[g] * math.exp(-self.step * self.w[g])

    def _slot(self, k, open_ports, amps):
        fired = {c: False for c, _ in amps}
        for g in self.groups:
            c, ports = g
            if all((c, p) in amps for p in ports) and min(amps[(c, p)] for p in ports) >= self.X(g):
                fired[c] = True
        opened = set(open_ports) if self.apply_gates else set()
        for g in self.groups:
            c, ports = g
            if all((c, p) in opened for p in ports) and all((c, p) in amps for p in ports) and not fired[c]:
                self.w[g] += self.a * k + self.b
        self.verification.append(dict(w=dict((f"{c}/{'+'.join(map(str, p))}", v) for (c, p), v in self.w.items())))
        return fired

    def true_phase(self, g, a_train):
        s = math.log(self.groups[g] / a_train) / self.step - self.w[g]
        return s - math.ceil(s) + 1 if s != math.ceil(s) else 1.0


CELLS = [("c1_0", "both"), ("c1_1", "either"), ("c2_0", "copy")]
A_TRAIN = {"both": 1.6, "either": 2.0, "copy": 2.0}
X0 = {("c1_0", (1, 2)): 5.3, ("c1_1", (1,)): 3.1, ("c1_1", (2,)): 6.7, ("c2_0", (1,)): 2.9}
