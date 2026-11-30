"""Campaign v6: the launcher (campaign.py) assigns no verdict, and runs its phases in the text's order. Pure Python: every
child process, git push and simulation is replaced by a stub; nothing runs ngspice, Lean or the network.

  python -B tests/test_launcher_v6.py
"""
import ast
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import campaign as CP  # noqa: E402
import draw_v6  # noqa: E402
import rules_v6  # noqa: E402

SRC = (HERE / "campaign.py").read_text()
TEMPLATE = json.loads((HERE / "campaign_template_v6.json").read_text())


def plan_for(machine="K01", mode="rehearsal2", commit="a" * 40):
    ex = draw_v6.canon(dict(format=draw_v6.EXCLUDED_FORMAT, seeds=[]))
    d = draw_v6.draw(mode, commit, ex)
    p = dict(TEMPLATE, mode=mode, machine=machine, base="b" * 40, draw_sha256="c" * 64, draw_groups=d["groups"],
             groups=d["machines"][machine], zero_noise_case=d["zero_noise_case"])
    return p, d


class NoVerdict(unittest.TestCase):
    """§7: the launcher compares nothing; no verdict-driven deletion; no room_K3 designation; no seal push, no
    duplicate."""

    def test_no_comparison_and_no_verdict_in_the_code(self):
        tree = ast.parse(SRC)
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
                {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertFalse({x for x in names if x.startswith("compare")})
        self.assertFalse([c for c in consts if "compare_d" in c])
        for word in ("agrees", "verdict", "room_K3", "comparison.json", "sealpush", "remote_duplicate", "SEALS.txt"):
            self.assertFalse([c for c in consts if word in c and not c.startswith(("The campaign v6 driver", "Statuses"))],
                             word)
        for fn in ("after_comparison", "probe", "wait_for_seal", "seal_log_line", "fetch_seal", "remote_duplicate"):
            self.assertNotIn(f"def {fn}(", SRC)

    def test_d_never_solo(self):
        i = self.instance("XOR3")
        steps = {s[0]: s for s in i.steps_chain()}
        self.assertEqual(list(steps), ["deck", "inverters", "D", "v5", "seal"])
        self.assertNotIn("solo=1", [str(a) for a in steps["D"][1]])
        self.assertEqual(steps["seal"][1][-1], i.dir / "V5")            # the seal seals V5
        self.assertIn("solo=1", [str(a) for a in i.step_d4()[1]])
        r = i.step_round(2, dict(commit="d" * 40, branch="evidence/x"))
        self.assertIn(f"seal_log={'d' * 40}", [str(a) for a in r[1]])
        nz = i.step_round(1, dict(commit="d" * 40, branch="b"), name="NZ", scale=0)
        self.assertEqual(nz[0], "NZ")
        self.assertIn("scale=0", [str(a) for a in nz[1]])

    def instance(self, group):
        p, _ = plan_for()
        plan = CP.Plan(dict(p, kit_tree="/kit", noise_tree="/noise"), dict(mode="TEST"))
        m = CP.Machine.__new__(CP.Machine)
        m.plan, m.root = plan, Path(tempfile.mkdtemp())
        i = CP.Instance.__new__(CP.Instance)
        seed = plan.groups[group]["seeds"][0]
        i.m, i.plan, i.group, i.seed = m, plan, group, seed
        i.spec_path = Path(plan.groups[group]["spec"])
        i.s = CP.specmod.load(HERE / i.spec_path)
        i.audited = False
        i.dir = m.root / f"{i.s['tag']}_{seed}"
        return i

    def test_retention(self):
        self.assertTrue(CP.retained(self.instance("XOR3"), "N0"))
        self.assertFalse(CP.retained(self.instance("XOR3"), "N1"))
        self.assertFalse(CP.retained(self.instance("NOT1"), "N0"))
        for g in ("NOT1", "XOR3"):
            self.assertTrue(CP.retained(self.instance(g), "U"))              # every U run

    def test_u_keeps_its_raw_trace_and_publishes_its_hash(self):
        i = self.instance("XOR3")
        m = i.m
        m.lock = CP.threading.Lock()
        m.guard = lambda *a: (True, 100)

        def run_child(argv, cwd, log, limit):
            out = Path(argv[argv.index("untrained") + 2])
            out.mkdir(parents=True, exist_ok=True)
            (out / "trace.raw").write_bytes(b"raw U trace")
            (out / "trace.digest.json").write_text("{}\n")
            (out / "untrained_record.json").write_text('{"status": "done"}\n')
            return 0, 1.0, False

        boom = lambda *a, **k: (_ for _ in ()).throw(AssertionError("U is never extracted"))
        with mock.patch.object(CP, "run_child", run_child), mock.patch.object(CP.trace_extract, "extract", boom):
            res = CP.untrained(m, i, dict(commit="c" * 40, branch="b"))
        u = m.root / f"U_{i.dir.name}" / "U"
        self.assertTrue((u / "trace.raw").exists())                          # kept
        self.assertFalse((u / "extract").exists())                           # no extract
        self.assertEqual(res["raw_retained_sha256"], CP.sha(u / "trace.raw"))
        self.assertEqual(res["trace_digest_sha256"], CP.sha(u / "trace.digest.json"))
        self.assertEqual(json.loads((u.parent / "untrained.json").read_text()), res)   # what the U push carries
        self.assertFalse((m.root / "INCIDENTS.json").exists())               # no incident for the missing extract


class Plans(unittest.TestCase):
    def test_plans_command(self):
        _, d = plan_for()
        ps = draw_v6.plans(d, TEMPLATE, "b" * 40, ["K01", "K06"])
        for m, p in ps.items():
            self.assertEqual(CP.check_plan(p, TEMPLATE, "test"), [], m)

    def test_plan_agrees_with_the_draw(self):
        for k in draw_v6.MACHINES:
            p, _ = plan_for(k)
            self.assertEqual(CP.check_plan(p, TEMPLATE, "test"), [], k)
        p, _ = plan_for("K01", "campaign")
        self.assertEqual(CP.check_plan(p, TEMPLATE, "test"), [])

    def test_refusals(self):
        p, _ = plan_for()
        q = json.loads(json.dumps(p))
        q["groups"]["XOR3"]["seeds"] = q["groups"]["XOR3"]["seeds"][:-1]
        self.assertTrue(CP.check_plan(q, TEMPLATE, "test"))
        q = dict(p, zero_noise_case=None)
        self.assertTrue(CP.check_plan(q, TEMPLATE, "test"))
        q = dict(p, base="abc")
        self.assertTrue(CP.check_plan(q, TEMPLATE, "test"))
        q = dict(p, extra=1)
        self.assertTrue(CP.check_plan(q, TEMPLATE, "test"))
        q = dict(p, rounds=2)
        self.assertTrue(CP.check_plan(q, TEMPLATE, "test"))

    def test_template(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.json"
            f.write_text(json.dumps(TEMPLATE))
            CP.load_template("test", f)
            f.write_text(json.dumps(dict(TEMPLATE, u_deadline_s=3600)))
            CP.load_template("test", f)                                   # a test pass may shorten U's deadline
            with mock.patch.object(CP, "FROZEN_TEMPLATE_SHA256", CP.sha(f)), \
                    mock.patch.object(CP, "pins_check", lambda: {}):
                with self.assertRaises(SystemExit):
                    CP.load_template("campaign", f)                         # never in campaign mode (A.10)
            f.write_text(json.dumps(dict(TEMPLATE, u_deadline_s=0)))
            with self.assertRaises(SystemExit):
                CP.load_template("test", f)
            with self.assertRaises(SystemExit):
                CP.load_template("campaign", HERE / "campaign_template_v6.json")    # not the frozen sha until the freeze


class AfterRun(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.m = CP.Machine.__new__(CP.Machine)
        self.m.root, self.m.lock = self.root, CP.threading.Lock()
        self.f = self.root / "XOR3_1" / "N0"
        self.f.mkdir(parents=True)
        (self.f / "trace.raw").write_bytes(b"raw")
        (self.f / "trace.digest.json").write_text("{}\n")
        (self.f / "noisy_record.json").write_text('{"status": "failed: x"}\n')

    def fake_extract(self, folder):
        ex = Path(folder) / "extract"
        ex.mkdir()
        (ex / "extract.json").write_text("{}\n")
        (ex / "trace.raw").write_bytes(b"ext")
        (ex / "SHA256SUMS").write_text(f"{CP.sha(ex / 'extract.json')}  extract.json\n{CP.sha(ex / 'trace.raw')}  trace.raw\n")

    def test_deleted_whatever_the_run_gave(self):
        with mock.patch.object(CP.trace_extract, "extract", self.fake_extract):
            CP.after_run(self.m, "XOR3_1", self.f, keep=False)
        self.assertFalse((self.f / "trace.raw").exists())
        self.assertTrue((self.f / "extract" / "extract.json").exists())

    def test_kept_when_retained(self):
        with mock.patch.object(CP.trace_extract, "extract", self.fake_extract):
            CP.after_run(self.m, "XOR3_1", self.f, keep=True)
        self.assertTrue((self.f / "trace.raw").exists())

    def test_kept_when_the_extract_fails(self):
        def boom(folder):
            raise SystemExit("a vector is missing")
        with mock.patch.object(CP.trace_extract, "extract", boom):
            CP.after_run(self.m, "XOR3_1", self.f, keep=False)
        self.assertTrue((self.f / "trace.raw").exists())
        self.assertTrue((self.f / "extract_failed.json").exists())
        self.assertEqual(len(json.loads((self.root / "INCIDENTS.json").read_text())), 1)

    def test_kept_when_the_verification_fails(self):
        def bad(folder):
            self.fake_extract(folder)
            (Path(folder) / "extract" / "trace.raw").write_bytes(b"changed")
        with mock.patch.object(CP.trace_extract, "extract", bad):
            CP.after_run(self.m, "XOR3_1", self.f, keep=False)
        self.assertTrue((self.f / "trace.raw").exists())


class UPhase(unittest.TestCase):
    def setUp(self):
        self.p, self.d = plan_for("K13")                          # the first XOR3 seed of rehearsal 2 is on K13
        self.plan = CP.Plan(dict(self.p, kit_tree="/k", noise_tree="/n"), dict(mode="TEST"))
        self.m = CP.Machine.__new__(CP.Machine)
        self.m.plan, self.m.root = self.plan, Path(tempfile.mkdtemp())
        self.insts = []
        for g, gp in self.plan.groups.items():
            for s in gp["seeds"]:
                i = mock.Mock(group=g, seed=s)
                self.insts.append(i)
        self.ran = []

    def run_phase(self, fate_seq, clock):
        seq = iter(fate_seq)
        with mock.patch.object(CP, "fates", lambda m, rec: (next(seq), [])), \
                mock.patch.object(CP, "untrained", lambda m, i, r: self.ran.append((i.group, i.seed)) or dict(ok=None)), \
                mock.patch.object(CP.time, "sleep", lambda s: None), mock.patch.object(CP.time, "time", clock):
            return CP.u_phase(self.m, self.insts, {}, dict(commit="c" * 40, branch="b"), 0.0)

    def test_designated_here(self):
        g = self.p["draw_groups"]
        first = g["XOR3"][0]                                       # on K13 in rehearsal 2
        fate = {k: {s: False for s in v} for k, v in g.items()}
        fate["XOR3"][first] = True
        out = self.run_phase([fate], lambda: 0.0)
        self.assertEqual(out["XOR3"]["state"], "run")
        self.assertEqual(self.ran, [("XOR3", first)])
        self.assertEqual(out["NOT1"]["state"], "no eligible U")

    def test_deadline_names_missing_records(self):
        g = self.p["draw_groups"]
        x = g["XOR3"]
        mine = [s for s in x if self.plan.holder("XOR3", s) == "K13"]
        fate = {k: {s: False for s in v} for k, v in g.items()}
        for s in x[:x.index(mine[1])]:
            fate["XOR3"].pop(s, None)                               # earlier seeds: their records not public
        fate["XOR3"][mine[1]] = True
        for s in x[:x.index(mine[1])]:
            if self.plan.holder("XOR3", s) == "K13":
                fate["XOR3"][s] = False
        t = iter([0.0, rules_v6.U_DEADLINE_S - 1, rules_v6.U_DEADLINE_S + 1] + [10 ** 9] * 10)
        out = self.run_phase([fate] * 10, lambda: next(t))
        self.assertEqual(out["XOR3"]["state"], "U not designated")
        self.assertTrue(out["XOR3"]["missing_record_commits"])
        self.assertEqual(self.ran, [])                              # no fallback


class Phases(unittest.TestCase):
    """cmd_run's sequence (§2, §3): every stage D; the record commit; the stage D files; the barrier; N0 with the D4
    audit and the zero-noise case; N1..N3 on the designated instances only; U; one publication per stage."""

    def test_order_K01(self):
        self.order("K01")

    def test_order_K06(self):
        self.order("K06")                                           # holds D4 seeds, not the zero-noise case

    def order(self, machine):
        p, d = plan_for(machine)
        root = Path(tempfile.mkdtemp()) / "root"
        plan = CP.Plan(dict(p, kit_tree="/k", noise_tree="/n"), dict(mode="TEST"))
        events = []
        designated = {}

        def step(self_, name, argv, outputs, kind, cwd, cores=1):
            st = self_.status["steps"].get(name)
            if st:
                return st["status"] == "done"
            events.append((name, self_.dir.name))
            for f in outputs:
                q = self_.dir / f
                q.parent.mkdir(parents=True, exist_ok=True)
                if f == "V5/prediction.json":
                    des = self_.seed % 2 == 0
                    designated[self_.dir.name] = des
                    q.write_text(json.dumps(dict(eligible_K0=des, room_K3=des, v5=dict(
                        eligibility=dict(eligible=des), designated_noisy=des))))
                else:
                    q.write_text(f"{name}\n")
            if name == "inverters":
                (self_.dir / "inv" / "K3_BUDGET.json").write_text('{"ok": true}')
            self_.status["steps"][name] = dict(status="done", outputs={f: CP.sha(self_.dir / f) for f in outputs})
            self_.save()
            return True

        pubs, pub_files = [], {}

        def push_results(remote, branch, base, machine, kind, files, out):
            events.append(("publish", kind))
            pubs.append(kind)
            pub_files[kind] = set(files)
            log = json.loads(Path(out).read_text()) if Path(out).exists() else []
            log.append(dict(kind=kind, commit="e" * 40, files=len(files)))
            Path(out).write_text(json.dumps(log))
            return "e" * 40

        def push_record(remote, branch, base, rec, dirs, out):
            events.append(("record", None))
            Path(out).write_text(json.dumps(dict(commit="f" * 40, branch=branch, base=base)))
            return "f" * 40

        def barrier(*a):
            events.append(("barrier", None))
            return True, None

        def u_phase(m, insts, rec, record, last):
            events.append(("U", None))
            return {}

        sys.path.insert(0, str(HERE / "tests"))
        import old_paths_v6
        with old_paths_v6.guard("launch_v5"), mock.patch.object(CP, "check", lambda *a: (plan, b"{}", {})), \
                mock.patch.object(CP, "blocking_checks", lambda *a: events.append(("checks", None))), \
                mock.patch.object(CP, "set_env", lambda *a: "0" * 64), \
                mock.patch.object(CP, "build_kernel", lambda r: Path("/kb")), \
                mock.patch.object(CP, "check_trees", lambda raw: {}), \
                mock.patch.object(CP, "ngspice_running", lambda: 0), \
                mock.patch.object(CP, "processes_on", lambda r: []), \
                mock.patch.object(CP, "inventory", lambda *a: ""), \
                mock.patch.object(CP.signal, "signal", lambda *a: None), \
                mock.patch.object(CP.Instance, "step", step), \
                mock.patch.object(CP, "after_run", lambda *a, **k: None), \
                mock.patch.object(CP.RV, "push_record", push_record), \
                mock.patch.object(CP.RV, "push_results", push_results), \
                mock.patch.object(CP.RV, "barrier", barrier), \
                mock.patch.object(CP, "u_phase", u_phase), \
                mock.patch.dict(CP.os.environ, {}):
            self.assertTrue(CP.cmd_run("test", "t", "p", root))
        kinds = [e[0] for e in events]
        self.assertEqual(kinds[0], "checks")
        last_d = max(k for k, e in enumerate(events) if e[0] in CP.CHAIN)
        self.assertLess(last_d, kinds.index("record"))
        self.assertLess(kinds.index("record"), kinds.index("publish"))
        self.assertEqual(pubs[0], "stage_d")
        self.assertLess(kinds.index("publish"), kinds.index("barrier"))
        first_n = min(k for k, e in enumerate(events) if e[0] in ("N0", "D4", "NZ", "N1"))
        self.assertLess(kinds.index("barrier"), first_n)
        self.assertEqual(pubs, ["stage_d", "N0", "D4", "N1", "N2", "N3", "U", "result"])
        every = [f for k in pubs for f in pub_files[k]]
        self.assertEqual(len(every), len(set(every)))                 # no path published twice: each one only adds
        self.assertFalse(any(f.endswith("/status.json") or f.endswith("/RUNS.json") for f in every))
        for k in ("N0", "N1", "N2", "N3"):
            self.assertTrue(pub_files[k] and all(f"/status/{k}.json" in f for f in pub_files[k] if "/status/" in f))
        self.assertLess(max(k for k, e in enumerate(events) if e[0] == "N3"), kinds.index("U"))
        n0 = {e[1] for e in events if e[0] == "N0"}
        self.assertEqual(n0, set(designated))                       # N0 on every instance whose stage D is done
        n1 = {e[1] for e in events if e[0] == "N1"}
        self.assertEqual(n1, {k for k, v in designated.items() if v})   # N1-N3 on the designated ones only
        nz = [e[1] for e in events if e[0] == "NZ"]
        zc = p["zero_noise_case"]
        self.assertEqual(nz, [f"XOR3_{zc['seed']}"] if zc["machine"] == machine else [])
        d4 = {e[1] for e in events if e[0] == "D4"}
        want = {f"{CP.specmod.load(HERE / gp['spec'])['tag']}_{s}" for g, gp in plan.groups.items() for s in gp["d4_audit"]}
        self.assertEqual(d4, want)
        self.assertEqual(bool(want), machine == "K06")
        res = json.loads((root / "RESULT.json").read_text())
        self.assertNotIn("verdicts", json.dumps(res))
        self.assertNotIn("eligible", json.dumps(res["instances"]))


class Limits(unittest.TestCase):
    """§3: in campaign mode the network limits come from LIMITS.json; absent or malformed refuses."""

    def test_limits_file(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "LIMITS.json"
            with self.assertRaises(SystemExit):
                CP.campaign_limits(f)
            f.write_text(json.dumps(dict(format=CP.LIMITS_FORMAT, time_limits_s=dict(N=100, U=50, D4=8000))))
            lim, h = CP.campaign_limits(f)
            self.assertEqual(lim, dict(N=100.0, U=50.0, D4=8000.0))
            for bad in (dict(format="x", time_limits_s=dict(N=1, U=1, D4=1)),
                        dict(format=CP.LIMITS_FORMAT, time_limits_s=dict(N=1, U=1)),
                        dict(format=CP.LIMITS_FORMAT, time_limits_s=dict(N=1, U=1, D4=0)),
                        dict(format=CP.LIMITS_FORMAT, time_limits_s=dict(N=1, U=1, D4=1, D=5))):
                f.write_text(json.dumps(bad))
                with self.assertRaises(SystemExit):
                    CP.campaign_limits(f)
            f.write_text("{not json")
            with self.assertRaises(SystemExit):
                CP.campaign_limits(f)

    def test_d4_follows_stage_d_in_the_template(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "t.json"
            lim = dict(TEMPLATE["time_limits_s"], D4=TEMPLATE["time_limits_s"]["D"] + 1)
            f.write_text(json.dumps(dict(TEMPLATE, time_limits_s=lim)))
            with self.assertRaises(SystemExit):
                CP.load_template("test", f)


class Interrupted(unittest.TestCase):
    """The resume rule: a step found running is recorded interrupted and is never started again."""

    def test_never_rerun(self):
        p, _ = plan_for()
        plan = CP.Plan(dict(p, kit_tree="/k", noise_tree="/n"), dict(mode="TEST"))
        root = Path(tempfile.mkdtemp())
        m = CP.Machine(plan, root, dict(LAYERED_ENV_SHA256="e" * 64, LAYERED_KERNEL_BUILD="/kb"))
        g, seed = "XOR3", plan.groups["XOR3"]["seeds"][0]
        d = root / f"XOR3_{seed}"
        d.mkdir()
        (d / "status.json").write_text(json.dumps(dict(tag="XOR3", seed=seed, group=g, env_sha256="e" * 64,
                                                       steps={"N0": dict(status="running", started="x")})))
        i = CP.Instance(m, g, seed)
        self.assertEqual(i.status["steps"]["N0"]["status"], "interrupted")
        with mock.patch.object(CP, "run_child", lambda *a, **k: (_ for _ in ()).throw(AssertionError("rerun"))):
            self.assertFalse(i.step("N0", ["x"], [], "N", root))
            self.assertFalse(CP.Instance(m, g, seed).step("N0", ["x"], [], "N", root))   # nor after another start
        self.assertEqual(json.loads((d / "status.json").read_text())["steps"]["N0"]["status"], "interrupted")


class FailedStageD(unittest.TestCase):
    """§2: a failed stage D is recorded with the simulator's own status line, and its stage D files are hashed."""

    def setUp(self):
        p, _ = plan_for()
        plan = CP.Plan(dict(p, kit_tree="/k", noise_tree="/n"), dict(mode="TEST"))
        self.root = Path(tempfile.mkdtemp())
        self.m = CP.Machine(plan, self.root, dict(LAYERED_ENV_SHA256="e" * 64, LAYERED_KERNEL_BUILD="/kb"))
        self.g, self.seed = "XOR3", plan.groups["XOR3"]["seeds"][0]
        self.d = self.root / f"XOR3_{self.seed}"
        (self.d / "D").mkdir(parents=True)
        (self.d / "inv").mkdir()
        outs = dict(deck=["deck.spice"], inverters=["inv/inverter_gate.json", "inv/SHA256SUMS", "inv/K3_BUDGET.json"])
        for f in sum(outs.values(), []):
            (self.d / f).write_text(json.dumps(dict(ok=True)) + "\n")
        steps = {k: dict(status="done", ended="x", outputs={f: CP.sha(self.d / f) for f in v}) for k, v in outs.items()}
        steps["D"] = dict(status="failed", why="exit 1", ended="x")
        (self.d / "status.json").write_text(json.dumps(dict(tag="XOR3", seed=self.seed, group=self.g,
                                                            env_sha256="e" * 64, steps=steps)))
        self.line = "doAnalyses: Too many iterations without convergence (tran 1u 0.30632 0 200n)"
        for f in ("prediction.json", "fit_d.json", "cost_d.json"):
            (self.d / "D" / f).write_text("{}\n")
        (self.d / "D.log").write_text(f"setup\nfailed: {self.line}\n\n")

    def test_cause_from_the_record(self):
        (self.d / "D" / "record.json").write_text(json.dumps(dict(stage="D", status=f"failed: {self.line}")))
        i = CP.Instance(self.m, self.g, self.seed)
        self.assertFalse(i.stage_d_done())
        self.assertEqual(i.stage_d_cause(), f"D failed: {self.line}")
        rec = CP.RV.record("rehearsal2", "K01", "b" * 40, "p" * 64, [
            dict(instance=i.dir.name, group=i.group, seed=i.seed, dir=i.dir, stage_d_done=i.stage_d_done(),
                 cause=i.stage_d_cause(), prediction=i.prediction())])
        row = rec["instances"][0]
        self.assertEqual((row["status"], row["cause"], row["eligible"]), ("failed", f"D failed: {self.line}", None))
        self.assertEqual(sorted(row["files"]), ["D/cost_d.json", "D/fit_d.json", "D/prediction.json", "D/record.json",
                                                "deck.spice", "inv/K3_BUDGET.json", "inv/SHA256SUMS",
                                                "inv/inverter_gate.json"])

    def test_cause_from_the_log_then_the_exit_code(self):
        i = CP.Instance(self.m, self.g, self.seed)                # no D/record.json: the log's last line
        self.assertEqual(i.stage_d_cause(), f"D failed: failed: {self.line}")
        (self.d / "D.log").unlink()                              # neither: the exit code
        self.assertEqual(CP.Instance(self.m, self.g, self.seed).stage_d_cause(), "D failed: exit 1")

    def test_a_timeout_keeps_its_own_why(self):
        (self.d / "D" / "record.json").write_text(json.dumps(dict(stage="D", status=f"failed: {self.line}")))
        st = json.loads((self.d / "status.json").read_text())
        for status, why in (("timeout", "more than 60 s"), ("refused", "inv/K3_BUDGET.json is not ok"),
                            ("interrupted", None)):
            st["steps"]["D"] = dict(status=status, ended="x", **({"why": why} if why else {}))
            (self.d / "status.json").write_text(json.dumps(st))
            want = f"D {status}" + (f": {why}" if why else "")
            self.assertEqual(CP.Instance(self.m, self.g, self.seed).stage_d_cause(), want)


class OldPaths(unittest.TestCase):
    """§7: of launch_v5.py, only blocking_checks (and the helpers it calls) is ever called."""

    def test_blocking_checks_alone(self):
        sys.path.insert(0, str(HERE / "tests"))
        import old_paths_v6
        root = Path(tempfile.mkdtemp())
        with old_paths_v6.guard("launch_v5"), \
                mock.patch.object(CP.E4, "checks", lambda: dict(env=dict(ok=True))):
            CP.blocking_checks(root, None, False)                  # test mode, no chain-check folder
        out = json.loads((root / "CHECKS.json").read_text())[-1]
        self.assertTrue(out["envcheck"]["ok"] and out["chain_check"]["ok"])
        with old_paths_v6.guard("launch_v5"), \
                mock.patch.object(CP.E4, "checks", lambda: dict(env=dict(ok=True))):
            with self.assertRaises(SystemExit):
                CP.blocking_checks(root, None, True)                 # campaign mode refuses without the chain check

    def test_the_run_never_reaches_another_launch_v5_function(self):
        sys.path.insert(0, str(HERE / "tests"))
        import old_paths_v6
        import launch_v5
        with old_paths_v6.guard("launch_v5"):
            for n in ("cmd_run", "Runner", "seal_public", "prepare", "finish"):
                with self.assertRaises(AssertionError):
                    getattr(launch_v5, n)()


if __name__ == "__main__":
    unittest.main(verbosity=1)
