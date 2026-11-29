"""Tests of launch_v5.py's own logic (no simulation, no campaign run). Run: python3 -B tests/test_launch_v5.py"""
import json
import os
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
                                 guard_gb=guard, launch_gb=40.0, remote="origin", delay_s=0.0, rounds=3, u_groups=[])


def runner(p, root):
    m = types.SimpleNamespace(held=[], seal_lock=threading.Lock(), budget=L.PriorityBudget(p.cores))
    R = L.Runner.__new__(L.Runner)
    R.mode, R.plan, R.root, R.m, R.env_add, R.insts, R.allowance = "test", p, Path(root), m, {}, [], None
    R.stop, R.up0, R.cid0, R.lock = threading.Event(), L.uptime_s(), L.container_id("test"), threading.Lock()
    R.not_run, R.lost, R.est, R.allowance_gb = [], [], L.estimate_peak(p), None
    R.free_gb = lambda: 1000.0                       # the host's free disk plays no part in these tests
    R.run_dup = lambda x: dict(instance="dup", ok=True)
    R.run_u = lambda e: dict(instance=e.dir.name, ok=True)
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
    def __init__(self, d, tag="XOR3", front=True, seed=1):
        self.dir, self.spec_path, self.s = Path(d), Path("specs/xor3.json"), dict(tag=tag, front=front)
        self.status, self.group, self.seed = dict(steps={}), tag, seed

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


def designate(i):
    (i.dir / "V5").mkdir(parents=True, exist_ok=True)
    (i.dir / "V5" / "prediction.json").write_text(json.dumps(dict(v5=dict(designated_noisy=True))))


def schedule(R, insts, **kw):
    import concurrent.futures as cf
    controls, errors, dups = dict(U=[]), [], []
    with cf.ThreadPoolExecutor(max_workers=32) as ex:
        jobs = R.schedule(ex, insts, controls, errors, dups, tick_s=0.05, **kw)
    assert not errors, errors
    return jobs


def test_at_most_two_xor3_in_flight():
    """The running loop: XOR3 chains (deck, D, N0) and their noisy rounds never put a third instance in flight."""
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}, cores=8), d)
        live, peak, lock, log = set(), [0], threading.Lock(), []

        def work(inst, what):
            with lock:
                live.add(inst.dir.name)
                peak[0] = max(peak[0], len(live))
                log.append((what, inst.dir.name))
            time.sleep(0.03)
            with lock:
                live.discard(inst.dir.name)
            return True
        R.run_part = lambda inst, kind, steps: work(inst, kind)
        R.noisy_round = lambda inst, n: work(inst, f"N{n}")
        insts = [FakeInst(Path(d) / str(k), seed=k) for k in range(5)]
        for i in insts:
            designate(i)
        jobs = schedule(R, insts)
        assert peak[0] <= 2, peak
        assert all(j["status"] == "done" for j in jobs.values()), jobs
        first_noisy = min(k for k, (w, _) in enumerate(log) if w.startswith("N") and w != "N0")
        assert all(w in ("deck", "D", "N0") for w, _ in log[:first_noisy]) and \
            sum(w == "N0" for w, _ in log[:first_noisy]) == 5, "every own N0 is final before any noisy round"


def test_dup_first_and_noisy_after_every_own_N0():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}, cores=1, duplicates=[dict(spec="specs/not1.json", seed=7, home_machine="K02")]), d)
        log = []
        R.run_part = lambda inst, kind, steps: log.append(f"{inst.dir.name}/{kind}") or True
        R.noisy_round = lambda inst, n: log.append(f"{inst.dir.name}/N{n}") or True
        R.run_dup = lambda x: log.append("dup") or dict(ok=True)
        i = FakeInst(Path(d) / "a", tag="NOT1", front=False)
        designate(i)
        schedule(R, [i])
        assert log[0] == "dup" and log.index("a/N0") < log.index("a/N1"), log


def test_noisy_deferred_below_soft_margin_then_final():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}, guard=20.0), d)
        R.free_gb = lambda: 21.0                            # above the floor 20, below the soft margin 20 + 2.18
        R.est = dict(R.est, largest_noisy_raw_gb=2.18)
        R.run_part = lambda inst, kind, steps: True
        R.noisy_round = lambda inst, n: (_ for _ in ()).throw(AssertionError("a deferred round must not start"))
        i = FakeInst(d)
        designate(i)
        jobs = schedule(R, [i])
        assert jobs[f"{i.dir.name}/N0"]["status"] == "done"
        n1 = jobs[f"{i.dir.name}/N1"]
        assert n1["status"] == "held_for_disk" and n1["cause"].startswith("deferred for disk"), n1
        assert R.not_run and R.not_run[0]["cause"].startswith("deferred for disk")


def test_floor_holds_N0_with_its_cause():
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}, guard=20.0), d)
        R.free_gb = lambda: 19.5                            # below the floor
        R.run_part = lambda inst, kind, steps: (_ for _ in ()).throw(AssertionError("nothing starts below the floor"))
        i = FakeInst(d, tag="NOT1", front=False)
        jobs = schedule(R, [i])
        dk = jobs[f"{i.dir.name}/deck"]
        assert dk["status"] == "held_for_disk" and "below the floor" in dk["cause"], dk
        assert jobs[f"{i.dir.name}/N0"]["status"] == "not_run"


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



def test_raw_rule_no_final_newline_and_reference():
    import hashlib
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "r.raw"
        body = b"Title: x\nDate: Fri Nov 27 18:48:45  2026\nPlotname: y\nBinary:\n\x00\x0aDate:\x01?"
        f.write_bytes(body)                                     # no final newline; a "Date:" inside the binary part
        want = b"Title: x\nPlotname: y\nBinary:\n\x00\x0aDate:\x01?"
        try:
            L.raw_sha256_without_date(f)
            raise AssertionError("two lines start with Date: here, so it must refuse")
        except SystemExit as x:
            assert "not one" in str(x)
        body = b"Title: x\nDate: Fri Nov 27 18:48:45  2026\nPlotname: y\nBinary:\n\x00\x01?"
        f.write_bytes(body)
        assert L.raw_sha256_without_date(f) == (hashlib.sha256(b"Title: x\nPlotname: y\nBinary:\n\x00\x01?").hexdigest(),
                                                len(body) - len(b"Date: Fri Nov 27 18:48:45  2026\n"))
        assert len(b"Date: Fri Nov 27 18:48:45  2026\n") == 32 and want
    ref = json.loads(L.CHAIN_REF.read_text())
    assert ref["replay_json_sha256"].startswith("468b166c") and ref["raw_without_date_sha256"].startswith("f308736c")
    assert ref["raw_without_date_bytes"] == 16170849 - 32
    assert ref["cross_reference"]["published_raw_sha256"].startswith("f7ae92bc")


def test_no_test_reads_the_host_disk():
    """Every scheduling test injects free_gb: with the host's disk made to look nearly full, they still pass."""
    real = L.CP.free_gb
    L.CP.free_gb = lambda *a, **k: 0.5
    try:
        for t in (test_at_most_two_xor3_in_flight, test_dup_first_and_noisy_after_every_own_N0,
                  test_noisy_deferred_below_soft_margin_then_final, test_floor_holds_N0_with_its_cause):
            t()
    finally:
        L.CP.free_gb = real


def test_run_gates_in_campaign_mode():
    """`run` called directly: the allowance, and in campaign mode the last blocking checks, ok and of this container."""
    with tempfile.TemporaryDirectory() as d:
        p = plan({"NOT1": dict(spec="specs/not1.json", seeds=[4])})
        al = Path(d) / "A.json"
        al.write_text(json.dumps(dict(proven_writable_gb=L.estimate_peak(p)["peak_gb"] + 100)))
        kw = dict(allowance=str(al))

        def refused(needle, **k):
            try:
                L.run_gates(p, dict(kw, **k), d, True)
                raise AssertionError("must refuse")
            except SystemExit as e:
                assert needle in str(e), e
        refused("no CHECKS.json entry")
        ok = dict(at="t", container_id=L.container_id("campaign"), uptime_s=L.uptime_s(), envcheck=dict(ok=True),
                  chain_check=dict(ok=True))
        (Path(d) / "CHECKS.json").write_text(json.dumps([dict(ok, chain_check=dict(ok=False))]))
        refused("the last blocking checks failed")
        (Path(d) / "CHECKS.json").write_text(json.dumps([dict(ok, uptime_s="2000-01-01 00:00:00")]))
        L.run_gates(p, kw, d, True)                                    # uptime -s plays no part
        (Path(d) / "CHECKS.json").write_text(json.dumps([dict(ok, container_id="boot_id:another")]))
        refused("in another container")
        (Path(d) / "CHECKS.json").write_text(json.dumps([ok]))
        L.run_gates(p, kw, d, True)                                    # passes
        al.write_text(json.dumps(dict(proven_writable_gb=1.0)))
        refused("exceeds the proven writable")
        L.run_gates(p, {}, d, False)                                   # test mode: no allowance needed, no checks


def test_batch_refused_during_the_run_ends_the_loop():
    """A proven space below peak + guard seen during the run: every pending job is not run with that cause, and the
    loop ends (no busy loop)."""
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}), d)
        R.allowance_gb = 1.0
        R.est = dict(R.est, peak_gb=50.0)
        R.run_part = lambda inst, kind, steps: (_ for _ in ()).throw(AssertionError("nothing may start"))
        i = FakeInst(d, tag="NOT1", front=False)
        t = threading.Thread(target=lambda: schedule(R, [i]))
        t.start()
        t.join(10)
        assert not t.is_alive(), "the scheduling loop did not end"
        jobs = json.loads((Path(d) / "JOBS.json").read_text())
        assert jobs and all(j["status"] == "not_run" and "batch refused" in j["cause"] for j in jobs), jobs

def full_pins(d):
    """A FREEZE_PINS.json in D: this tree's pins plus every file of v5_rules.MUST_BE_PINNED_V5 at its sha256."""
    top = HERE.parents[1]
    pins = json.loads(L.CP.PINS.read_text())
    pins["groups"] = {k: {p: h for p, h in v.items() if p not in L.V.MUST_BE_PINNED_V5} for k, v in pins["groups"].items()}
    pins["groups"]["v5"] = {p: L.CP.sha(top / p) for p in L.V.MUST_BE_PINNED_V5}
    f = Path(d) / "FREEZE_PINS.json"
    f.write_text(json.dumps(pins))
    return f, pins


def pins_check_of(f):
    """campaign.pins_check's mismatches for the pins file F, outside the tree."""
    top = HERE.parents[1]
    files = {p: h for fs in json.loads(Path(f).read_text())["groups"].values() for p, h in fs.items()}
    return dict(mismatched=sorted(p for p, h in files.items() if not (top / p).is_file() or L.CP.sha(top / p) != h))


def test_v5_pins_guard_refuses_a_missing_or_changed_pin():
    """Campaign mode refuses when a file of MUST_BE_PINNED_V5 is missing from FREEZE_PINS.json or pinned with another
    sha256, in prepare itself (campaign.check stubbed: its own refusals are tested with campaign.py)."""
    old_pins, old_check = L.CP.PINS, L.CP.check
    with tempfile.TemporaryDirectory() as d:
        f, pins = full_pins(d)
        try:
            L.CP.PINS = f
            pc = pins_check_of(f)
            assert not set(pc["mismatched"]) & set(L.V.MUST_BE_PINNED_V5), pc["mismatched"]
            assert L.pinned_v5_refusal(pc) is None
            gone = "research/layered-networks/analysis_v5.py"
            del pins["groups"]["v5"][gone]
            f.write_text(json.dumps(pins))
            pc = pins_check_of(f)
            why = L.pinned_v5_refusal(pc)
            assert why and "not in FREEZE_PINS.json" in why and gone in why, why
            L.CP.check = lambda mode, template, plan_path: (types.SimpleNamespace(campaign={}), b"", dict(pins=pc))
            for mode, refused in (("campaign", True), ("test", False)):
                try:
                    L.prepare(mode, "T", "P", None)
                    got = False
                except L.Refused as e:
                    got = gone in str(e)
                except Exception:
                    got = False                          # past the guard: the stub plan is not a real one
                assert got == refused, (mode, got)
            pins["groups"]["v5"][gone] = "0" * 64
            f.write_text(json.dumps(pins))
            why = L.pinned_v5_refusal(pins_check_of(f))
            assert why and "differ from FREEZE_PINS.json" in why and gone in why, why
        finally:
            L.CP.PINS, L.CP.check = old_pins, old_check


class SealedInst(FakeInst):
    """A FakeInst with a pushed seal-log commit, whose N0 can start."""

    def seal_log(self):
        return ("c" * 40, "evidence/test-seals")

    def steps_round(self, n, seal):
        return [(f"N{n}", ["x"], [], "N", HERE, 1, ), (f"C{n}", ["x"], [], "C", HERE, 1)]


def test_seal_public_retries_then_runs_or_refuses():
    """A passing fetch failure then success: the N0 runs. Four failures: the N0 is refused, "seal not public", with
    four journal entries, one per attempt. The waits are those of SEAL_PUBLIC_WAITS_S (here zero)."""
    old = L.seal_public
    try:
        for answers, runs in (([(False, "fetch of evidence/test-seals failed: timeout"), (True, "public")], True),
                              ([(False, "fetch of evidence/test-seals failed: timeout")] * 4, False)):
            with tempfile.TemporaryDirectory() as d:
                R = runner(plan({}), d)
                R.seal_waits = (0, 0, 0)
                i = SealedInst(Path(d) / "XOR3_1")
                i.dir.mkdir()
                (i.dir / "seal_push.json").write_text(json.dumps(dict(commit="c" * 40, branch="evidence/test-seals")))
                seq = list(answers)
                L.seal_public = lambda remote, branch, commit: seq.pop(0)
                started = []
                R.step = lambda inst, name, *a: started.append(name) or False
                assert R.round(i, 0) is False
                log = [json.loads(x) for x in (Path(d) / "JOURNAL.jsonl").read_text().splitlines()]
                att = [x for x in log if x.get("step") == "N0" and "seal_public" in x]
                assert [x["attempt"] for x in att] == list(range(1, len(answers) + 1)), att
                if runs:
                    assert started == ["N0"] and "N0" not in i.status["steps"], (started, i.status)
                else:
                    st = i.status["steps"]["N0"]
                    assert not started and st["status"] == "refused" and "seal not public" in st["why"], st
                    assert "after 4 attempts" in st["why"] and len(att) == 4, st
    finally:
        L.seal_public = old


def test_seal_public_retry_waits_grow():
    """Four attempts at most, with the growing waits between them, and no wait after the last."""
    slept = []
    old = L.seal_public
    try:
        L.seal_public = lambda remote, branch, commit: (False, "down")
        ok, why, k = L.seal_public_retry("r", "b", "c", on_attempt=lambda *a: None, sleep=slept.append)
        assert (ok, k) == (False, 4) and slept == list(L.SEAL_PUBLIC_WAITS_S) == sorted(slept), (ok, k, slept)
    finally:
        L.seal_public = old


def test_noisy_round_closed_with_its_first_entry_not_done():
    """A noisy round whose N1 is done and whose C1 failed is closed "failed" with C1's cause, and listed in
    noisy_not_run with it; never "done"."""
    with tempfile.TemporaryDirectory() as d:
        R = runner(plan({}), d)
        R.run_part = lambda inst, kind, steps: True

        def noisy(inst, n):
            inst.status["steps"][f"N{n}"] = dict(status="done", why="")
            if n == 1:
                inst.status["steps"]["C1"] = dict(status="failed", why="compare_d2 exit 1")
                return False
            inst.status["steps"][f"C{n}"] = dict(status="done", why="")
            return True
        R.noisy_round = noisy
        i = FakeInst(d)
        designate(i)
        jobs = schedule(R, [i])
        n1 = jobs[f"{i.dir.name}/N1"]
        assert n1["status"] == "failed" and n1["cause"] == "C1: compare_d2 exit 1", n1
        assert [x for x in R.not_run if x["round"] == "N1"] == [dict(instance=i.dir.name, round="N1",
                                                                    cause="C1: compare_d2 exit 1")], R.not_run
        assert jobs[f"{i.dir.name}/N2"]["status"] == "done"


def test_container_identity_is_boot_id_not_uptime():
    """`uptime -s` alternating between two values (as procps gives it near a second boundary) never triggers a
    container change, in the runner's step, in run_gates or at resume; a changed boot_id triggers all three."""
    old = L.uptime_s, L.BOOT_ID
    flip = iter(["2026-11-29 18:52:24", "2026-11-29 18:52:25"] * 1000)
    try:
        L.uptime_s = lambda: next(flip)
        with tempfile.TemporaryDirectory() as d:
            bid = Path(d) / "boot_id"
            bid.write_text("11111111-2222-3333-4444-555555555555\n")
            L.BOOT_ID = bid
            assert L.container_id("campaign") == "boot_id:11111111-2222-3333-4444-555555555555"
            assert len({L.uptime_s() for _ in range(10)}) == 2                     # the stub does alternate
            root = Path(d) / "root"
            root.mkdir()
            R = runner(plan({}), root)
            R.cid0 = L.container_id("test")
            ran = []

            class I:
                dir, status = root / "X", dict(steps={})

                def step(self, *a):
                    ran.append(a[0])
                    return True
            for k in range(5):
                assert R.step(I(), f"s{k}", [], [], "x", HERE) is True
            assert ran == [f"s{k}" for k in range(5)] and not (root / "CONTAINER_CHANGED.json").exists()
            ok = dict(at="t", container_id=L.container_id("campaign"), envcheck=dict(ok=True), chain_check=dict(ok=True))
            (root / "CHECKS.json").write_text(json.dumps([ok]))
            L.run_gates(plan({}), {}, root, False)
            old_allow = L.allowance_check
            L.allowance_check = lambda *a: None
            try:
                for _ in range(4):
                    L.run_gates(plan({}), {}, root, True)                              # never refused by uptime
                (root / "CONTAINER_START.json").write_text(json.dumps(dict(container_id=L.container_id("test"))))
                assert L.resume_container_changed(root, "test") is False
                bid.write_text("99999999-2222-3333-4444-555555555555\n")            # a new container
                assert L.resume_container_changed(root, "test") is True
                assert list(root.glob("CONTAINER_CHANGED_resume_*.json"))
                try:
                    L.run_gates(plan({}), {}, root, True)
                    raise AssertionError("run_gates must refuse in another container")
                except SystemExit as e:
                    assert "in another container" in str(e), e
            finally:
                L.allowance_check = old_allow
            assert R.step(I(), "s5", [], [], "x", HERE) is False and "s5" not in ran
            ch = json.loads((root / "CONTAINER_CHANGED.json").read_text())
            assert ch["old"].endswith("555555555555") and ch["new"].startswith("boot_id:9999"), ch
    finally:
        L.uptime_s, L.BOOT_ID = old


def test_container_id_falls_back_to_btime_and_ignores_the_test_file_outside_test_mode():
    old = L.BOOT_ID, L.PROC_STAT
    try:
        with tempfile.TemporaryDirectory() as d:
            L.BOOT_ID = Path(d) / "missing"
            st = Path(d) / "stat"
            st.write_text("cpu  1 2 3\nbtime 1795975573\nprocesses 9\n")
            L.PROC_STAT = st
            assert L.container_id("campaign") == "btime:1795975573"
            f = Path(d) / "fake"
            f.write_text("abc\n")
            os.environ[L.TEST_BOOT_ID_ENV] = str(f)
            try:
                assert L.container_id("test") == "boot_id:abc"
                assert L.container_id("campaign") == "btime:1795975573"           # never in campaign mode
            finally:
                del os.environ[L.TEST_BOOT_ID_ENV]
    finally:
        L.BOOT_ID, L.PROC_STAT = old


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
