"""Campaign v7: the sealed-command replay (arms.trim_session through sim_terminal.NetTerminal) on a fake CalNetwork
(no simulator): every round of an arm receives the same command stream; the sham arm the same commands, gates closed;
the logs pass the boundary check; a tampered plan is refused.

  python -B tests/test_replay.py
"""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import arms  # noqa: E402
import boundary_check as B  # noqa: E402
import controller as C  # noqa: E402
from fakes import A_TRAIN, CELLS, X0, FakeNet  # noqa: E402


class FakeSes:
    def __init__(self):
        self.now, self.dc, self.calls = 0.0, {}, []

    def alter_dc(self, name, v):
        self.dc[name] = v
        self.calls.append(("alter_dc", name, v))

    def run(self, t, stops=None):
        self.now = max(self.now, t)
        return t

    def last(self, node):
        return 0.0


class FakeCalNet:
    """The CalNetwork surface NetTerminal uses; no latch ever fires; u moves by k on each applied gate."""

    def __init__(self, cells):
        self.cfg = dict(calendar=dict(gate_lead_tu=1, watch_tu=5))
        self.next_T, self.slot_ns, self.delta, self.tu_ns = 1000, 100, 3, 1
        self.text = ".param vhi=1.2 vlo=0.2\n"
        self.ses = FakeSes()
        self.slots = []
        self.cells = [c for c, _ in cells]
        self.u = {c: [0.0, 0.0] for c in self.cells}
        self.gates = set()
        self.pulses = []

    def snap(self, t):
        return t

    def ns(self, v):
        return v

    def measure_u(self):
        return {c: list(v) for c, v in self.u.items()}

    def gate_ports(self, writing):
        self.gates = set(writing)

    def pulse(self, c, p, date, a):
        self.pulses.append((c, p, a))
        if (c, p) in self.gates:
            k = (self.ses.dc.get("vhi", 1.2) - 0.2) / 1.0
            self.u[c][p - 1] -= 0.001 * k


def sealed_plan():
    net = FakeNet(X0)
    cal = C.calibrate(net, CELLS, A_TRAIN)
    return C.plan(cal), dict(session="calib", actions=json.loads(json.dumps(net.actions)))


class Replay(unittest.TestCase):
    def test_rounds_get_the_same_stream(self):
        p, calib_log = sealed_plan()
        self.assertTrue(p["writes"])
        logs = {}
        with tempfile.TemporaryDirectory() as t:
            for arm in ("selftrim", "sham"):
                for r in ("D", "N0", "N1", "N2", "N3"):
                    net = FakeCalNet(CELLS)
                    arms.trim_session(net, arm, p, Path(t) / arm / r)
                    logs[(arm, r)] = json.loads((Path(t) / arm / r / "TRIM_ACTIONS.json").read_text())
                    ver = json.loads((Path(t) / arm / r / "TRIM_VERIFY.json").read_text())
                    slots = [x for x in ver["records"] if x["event"] == "slot"]
                    self.assertEqual(len(slots), len(p["writes"]))
                    for x in slots:
                        self.assertTrue(x["gates_commanded"])
                        self.assertEqual(x["gates_applied"], [] if arm == "sham" else x["gates_commanded"])
                    moved = any(v != 0.0 for vs in net.u.values() for v in vs)
                    self.assertEqual(moved, arm == "selftrim")
                    self.assertEqual(net.ses.dc.get("vhi"), 1.2)            # levels restored
                    self.assertEqual(net.slots, [])                         # trim slots are not network slots
        acts = {k: v["actions"] for k, v in logs.items()}
        self.assertTrue(all(a == acts[("selftrim", "N0")] for a in acts.values()))
        self.assertTrue(all(v["plan_sha256"] == p["sha256"] for v in logs.values()))
        ok, bad, _ = B.check(CELLS, A_TRAIN, calib_log, p, list(logs.values()))
        self.assertTrue(ok, bad)

    def test_one_reset_per_trim_session(self):
        p, _ = sealed_plan()
        net = FakeCalNet(CELLS)
        net.slots.append({})                                                # the network already ran a slot
        with tempfile.TemporaryDirectory() as t, self.assertRaises(RuntimeError):
            arms.trim_session(net, "selftrim", p, t)

    def test_tampered_plan_refused(self):
        p, _ = sealed_plan()
        q = copy.deepcopy(p)
        q["writes"][0]["k"] = 0.9
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "PLAN.json"
            f.write_text(json.dumps(q))
            with self.assertRaises(SystemExit):
                arms.load_plan(f)
            f.write_text(json.dumps(p))
            self.assertEqual(arms.load_plan(f)["sha256"], p["sha256"])

    def test_sealed_calibration_replays(self):
        # the documents arms.cmd_calib writes, labels included, pass the boundary check (plan sha256 to the bit)
        net = FakeNet(X0)
        cal = C.calibrate(net, CELLS, A_TRAIN)
        docs = json.loads(json.dumps(arms.seal_calib(net, cal, 1 / 64, spec="XOR3", seed=36892, noise_seed=368924)))
        self.assertEqual({k: docs["CALIB_ACTIONS.json"][k] for k in ("spec", "seed", "noise_seed")},
                         dict(spec="XOR3", seed=36892, noise_seed=368924))
        self.assertNotIn("seed", docs["CALIB.json"])
        ok, bad, det = B.check(CELLS, A_TRAIN, docs["CALIB_ACTIONS.json"], docs["PLAN.json"])
        self.assertTrue(ok, bad)
        self.assertEqual(det["replayed_plan_sha256"], docs["PLAN.json"]["sha256"])
        # a label inside the hashed calibration (the e2e bug) breaks the plan's sha256
        lab = dict(cal, seed=36892)
        ok, bad, _ = B.check(CELLS, A_TRAIN, docs["CALIB_ACTIONS.json"], C.plan(lab, tau_min=1 / 64))
        self.assertFalse(ok)
        self.assertIn("plan: the plan of the replayed calibration is not the sealed plan", bad)

    def test_tau_min_below_k_min_replays(self):
        # a placeholder tau_min of 1/128 is sealed as given and used as 1/64; the boundary check replays it
        net = FakeNet(X0)
        cal = C.calibrate(net, CELLS, A_TRAIN)
        docs = json.loads(json.dumps(arms.seal_calib(net, cal, 1 / 128, spec="XOR3", seed=1, noise_seed=14)))
        self.assertEqual((docs["PLAN.json"]["tau_min_given"], docs["PLAN.json"]["tau_min"]), (1 / 128, 1 / 64))
        ok, bad, _ = B.check(CELLS, A_TRAIN, docs["CALIB_ACTIONS.json"], docs["PLAN.json"])
        self.assertTrue(ok, bad)

    def test_unknown_arm_refused(self):
        p, _ = sealed_plan()
        with tempfile.TemporaryDirectory() as t, self.assertRaises(ValueError):
            arms.trim_session(FakeCalNet(CELLS), "half", p, t)


if __name__ == "__main__":
    unittest.main()
