"""Tests of launch_v5.py's own logic (no simulation, no campaign run). Run: python3 -B tests/test_launch_v5.py"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import types

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import launch_v5 as L  # noqa: E402


def plan(groups, keep_raw=(), duplicates=(), cores=4, guard=20.0):
    return types.SimpleNamespace(groups=groups, keep_raw=set(keep_raw), duplicates=list(duplicates), cores=cores,
                                 guard_gb=guard, launch_gb=40.0, remote="origin", delay_s=0.0, rounds=3)


def runner(p, root):
    m = types.SimpleNamespace(held=[], seal_lock=threading.Lock(), budget=L.PriorityBudget(p.cores))
    R = L.Runner.__new__(L.Runner)
    R.mode, R.plan, R.root, R.m, R.env_add, R.insts, R.allowance = "test", p, Path(root), m, {}, [], None
    R.xor3, R.stop, R.up0, R.lock = threading.BoundedSemaphore(L.XOR3_IN_FLIGHT), threading.Event(), L.uptime_s(), threading.Lock()
    R.not_run, R.lost, R.est = [], [], L.estimate_peak(p)
    R.table = Path(root) / "RUNS_TABLE.tsv"
    R.table.write_text("header\n")
    return R


def test_estimate_and_start_refusal():
    p = plan({"XOR3": dict(spec="specs/xor3.json", seeds=[1, 2, 3]), "NOT1": dict(spec="specs/not1.json", seeds=[4])},
             keep_raw=["XOR3_1"], duplicates=[dict(spec="specs/xor3.json")])
    e = L.estimate_peak(p)
    assert e["counts"]["XOR3"] == 3 and e["largest_noisy_raw_gb"] == 2.18
    assert abs(e["certain_gb"] - (3 * (0.014 + 0.32) + (0.008 + 0.02) + 1.85 + 3 * 2.18 + 1.85)) < 0.02
    with tempfile.TemporaryDirectory() as d:
        a = Path(d) / "A.json"
        a.write_text(json.dumps(dict(proven_writable_gb=e["peak_gb"] + 20.5)))
        assert L.allowance_check(p, dict(allowance=str(a)), True)["proven_writable_gb"]
        a.write_text(json.dumps(dict(proven_writable_gb=e["peak_gb"] + 19.5)))
        try:
            L.allowance_check(p, dict(allowance=str(a)), True)
            raise AssertionError("must refuse")
        except SystemExit as x:
            assert "exceeds the proven writable" in str(x)
        try:
            L.allowance_check(p, {}, True)
            raise AssertionError("campaign mode needs an allowance")
        except SystemExit as x:
            assert "allowance=FILE" in str(x)


def test_bounded_probe_writes_the_cap_and_deletes():
    with tempfile.TemporaryDirectory() as d:
        assert L.probe_allowance(Path(d) / "p", 1)
        a = json.loads((Path(d) / "p" / "ALLOWANCE.json").read_text())
        assert a["bytes_written"] == 10 ** 9 and a["proven_writable_gb"] == 1.0 and a["stopped_by"] == "cap reached"
        assert a["statement"].startswith("at least 1.000 GB writable, proven at ")
        assert not (Path(d) / "p" / "allowance_probe").exists()


def test_priority_budget_serves_noisy_last():
    b = L.PriorityBudget(1)
    b.acquire(1)
    order = []

    def lo():
        with L.NOISY:
            b.acquire(1)
            order.append("noisy")
            b.release(1)

    def hi():
        b.acquire(1)
        order.append("N0/dup")
        b.release(1)
    t1 = threading.Thread(target=lo)
    t1.start()
    time.sleep(0.1)
    t2 = threading.Thread(target=hi)
    t2.start()
    time.sleep(0.1)
    b.release(1)
    t1.join(2)
    t2.join(2)
    assert order == ["N0/dup", "noisy"], order


class FakeInst:
    def __init__(self, d, tag="XOR3", front=True):
        self.dir, self.spec_path, self.s = Path(d), Path("specs/xor3.json"), dict(tag=tag, front=front)
        self.status = dict(steps={})

    def steps_chain(self):
        d = self.dir
        return [("deck", ["x"], ["deck.spice"], "deck", HERE, 1), ("D", ["x"], ["D/record.json"], "D", HERE, 1),
                ("seal", ["py", "stage_d6.py", "seal", d / "seal", d / "D"], ["seal/SHA256SUMS"], "seal", HERE, 1),
                ("sealpush", ["x"], ["seal_push.json"], "seal", HERE, 1)]

    def seal_log(self):
        return None

    def save(self):
        pass

    def done(self, name):
        return False


def test_chain_steps_v5_step_and_seal_of_V5():
    with tempfile.TemporaryDirectory() as d:
        i = FakeInst(d)
        R = runner(plan({}), d)
        names = [s[0] for s in R.chain_steps(i)]
        assert names == ["deck", "D", "v5", "seal", "sealpush"]
        v5 = [s for s in R.chain_steps(i) if s[0] == "v5"][0]
        assert "augment" in [str(a) for a in v5[1]] and any(str(a).startswith("inverters=") for a in v5[1])
        seal = [s for s in R.chain_steps(i) if s[0] == "seal"][0]
        assert seal[1][-1] == i.dir / "V5" and i.dir / "D" not in seal[1]


def test_at_most_two_xor3_in_flight():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}), d)
        live, peak, lock = [0], [0], threading.Lock()

        def step(inst, *a, **k):
            with lock:
                live[0] += 1
                peak[0] = max(peak[0], live[0])
            time.sleep(0.05)
            with lock:
                live[0] -= 1
            return True
        R.step = step
        R.round = lambda inst, n: True
        insts = [FakeInst(Path(d) / str(k)) for k in range(6)]
        ts = [threading.Thread(target=R.phase_a, args=(i,)) for i in insts]
        [t.start() for t in ts]
        [t.join(5) for t in ts]
        assert peak[0] == 2, peak


def test_noisy_deferred_below_soft_margin():
    with tempfile.TemporaryDirectory() as d:
        p = plan({"XOR3": dict(spec="specs/xor3.json", seeds=[1])}, guard=1e6)
        R = runner(p, d)
        R.round = lambda inst, n: (_ for _ in ()).throw(AssertionError("a deferred round must not start"))
        assert R.phase_b(FakeInst(d), 1) is False
        assert R.not_run[0]["cause"].startswith("deferred for disk") and R.m.held[0]["step"] == "N1"


def test_seal_gate_refuses_without_pushed_seal():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}), d)
        i = FakeInst(d)
        assert R.round(i, 0) is False
        assert i.status["steps"]["N0"]["status"] == "refused" and "seal" in i.status["steps"]["N0"]["why"]


def test_designated_reads_the_sealed_v5_field_only():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}), d)
        i = FakeInst(d)
        assert R.designated(i) is False
        (i.dir / "V5").mkdir()
        (i.dir / "V5" / "prediction.json").write_text(json.dumps(dict(v5=dict(designated_noisy=True), room_K3=False)))
        assert R.designated(i) is True


def test_commit_refuses_outside():
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
        run("init", "-q")
        (Path(d) / "batch").mkdir()
        (Path(d) / "batch" / "a.txt").write_text("a")
        (Path(d) / "other.txt").write_text("b")
        run("add", "other.txt")                      # a staged path outside the batch
        try:
            L.cmd_commit(Path(d) / "batch", "batch K01")
            raise AssertionError("must refuse")
        except SystemExit as x:
            assert "outside" in str(x), x


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
