"""Campaign v7: unit tests of the runner (campaign_v7.py): the pair graph, the D-5 rerun, the D-13 option, the plan
checks. No simulation: v6's child launcher is replaced, in this test only, by a fake that writes the step's outputs.

  python -B tests/test_campaign_v7.py
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import campaign_v7 as R  # noqa: E402

LIMITS = {k: 60 for k in R.KINDS}


def plan(**kw):
    p = dict(mode="test", machine="K01", seeds=[11111, 22222], draw_sha256="0" * 64, overlay="config_inverter_c5.json",
             testError_rule="one-port", kit_tree="/kit", noise_tree="/noise", kit_commit="k", noise_commit="n",
             threads=1, cores=4, disk_guard_gb=0, time_limits_s=dict(LIMITS), remote="/remote.git", base="0" * 40,
             tau_min="1/64", single_port=False, eta_k3=0)
    p.update(kw)
    return p


class FakeChildren:
    """Writes every output of the step (V6.Instance.step checks they exist); FAIL: names that exit 1."""

    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, argv, cwd, log, timeout):
        name = Path(log).stem
        self.calls.append(name)
        if name in self.fail:
            return 1, 0.0, False
        pair = Path(log).parent
        for o in self.outputs[(pair.name, name)]:
            (pair / o).parent.mkdir(parents=True, exist_ok=True)
            (pair / o).write_text("{}\n" if o.endswith(".json") else f"{name}\n")
        return 0, 0.0, False


def run(tmp, p, fake, publisher=None):
    pl = R.Plan(p, "test")
    root = Path(tmp)
    m = R.Machine(pl, root, dict(LAYERED_ENV_SHA256="e"))
    fake.outputs = {}
    for s in pl.seeds:
        pr = R.Pair(m, s)
        for st in pr.steps_chain() + [pr.step_round(a, n, dict(commit="c", branch="b")) for n in (0, 1, 2, 3)
                                      for a in R.ARMS]:
            fake.outputs[(pr.dir.name, st[0])] = st[2]
    saved = R.V6.run_child
    R.V6.run_child = fake
    try:
        return R.run_pairs(pl, root, dict(LAYERED_ENV_SHA256="e"), (publisher or R.LocalPublisher)(*((pl, root) if publisher else (root,))))
    finally:
        R.V6.run_child = saved


class Graph(unittest.TestCase):
    def test_steps(self):
        with tempfile.TemporaryDirectory() as t:
            pl = R.Plan(plan(), "test")
            pr = R.Pair(R.Machine(pl, Path(t), dict(LAYERED_ENV_SHA256="e")), 11111)
            names = [s[0] for s in pr.steps_chain()]
            self.assertEqual(names, ["deck", "inverters", "calib", "D_selftrim", "v5_selftrim", "seal_selftrim",
                                     "D_sham", "v5_sham", "seal_sham"])
            d = dict((s[0], s) for s in pr.steps_chain())
            self.assertIn("calib", [str(x) for x in d["calib"][1]])
            self.assertIn("sham", [str(x) for x in d["D_sham"][1]])
            n = pr.step_round("sham", 2, dict(commit="c", branch="b"))
            self.assertEqual(n[0], "N2_sham")
            self.assertTrue(str(n[1][n[1].index("stagen") + 2]).endswith("calib/PLAN.json"))
            self.assertIn("sham/N2/TRIM_ACTIONS.json", n[2])

    def test_threads_option(self):
        with tempfile.TemporaryDirectory() as t:
            pl = R.Plan(plan(threads="2x2"), "test")
            pr = R.Pair(R.Machine(pl, Path(t), dict(LAYERED_ENV_SHA256="e")), 11111)
            st = pr.step_round("selftrim", 0, dict(commit="c", branch="b"))
            self.assertEqual(st[1][:2], ["env", "OMP_NUM_THREADS=2"])
            self.assertEqual(st[5], 2)
            pl1 = R.Plan(plan(), "test")
            st1 = R.Pair(R.Machine(pl1, Path(t) / "x", dict(LAYERED_ENV_SHA256="e")), 11111).step_round("selftrim", 0, {
                "commit": "c", "branch": "b"})
            self.assertNotEqual(st1[1][0], "env")
            self.assertEqual(st1[5], 1)


class Plans(unittest.TestCase):
    def test_refusals(self):
        with self.assertRaises(SystemExit):
            R.Plan(plan(), "campaign")
        with self.assertRaises(SystemExit):
            R.Plan(plan(threads=2), "test")
        with self.assertRaises(SystemExit):
            R.Plan(plan(threads="2x2", cores=8), "test")
        with self.assertRaises(SystemExit):
            R.Plan(dict(plan(), extra=1), "test")
        with self.assertRaises(SystemExit):
            R.Plan(plan(time_limits_s={"N": 1}), "test")
        for bad in (dict(tau_min="0"), dict(tau_min="x"), dict(single_port=1), dict(eta_k3=-1)):
            with self.assertRaises(SystemExit):
                R.Plan(plan(**bad), "test")
        pr = R.Pair(R.Machine(R.Plan(plan(tau_min="1/32", single_port=True), "test"), Path(tempfile.mkdtemp()),
                              dict(LAYERED_ENV_SHA256="e")), 11111)
        argv = [str(x) for x in dict((s[0], s) for s in pr.steps_chain())["calib"][1]]
        self.assertIn("tau_min=1/32", argv)
        self.assertIn("single_port=1", argv)

    def test_placeholders_listed(self):
        self.assertIn("epsilon", R.placeholders_missing())


class Runs(unittest.TestCase):
    def test_full_pair_graph(self):
        with tempfile.TemporaryDirectory() as t:
            fake = FakeChildren()
            res = run(t, plan(), fake)
            self.assertEqual(res["job_errors"], [])
            for p in res["pairs"]:
                self.assertTrue(all(v == "done" for v in p["steps"].values()), p["steps"])
                self.assertEqual(len(p["steps"]), 9 + 8)
            for k in ("record", "N0", "N1", "N2", "N3", "result"):
                self.assertTrue((Path(t) / "PUBLISHED" / k).is_dir(), k)
            self.assertTrue((Path(t) / "PUBLISHED" / "record" / "XOR3_11111" / "calib" / "PLAN.json").is_file())

    def test_failed_arm_skips_only_that_arm(self):
        with tempfile.TemporaryDirectory() as t:
            res = run(t, plan(seeds=[11111]), FakeChildren(fail={"D_sham"}))
            st = res["pairs"][0]["steps"]
            self.assertEqual(st["D_sham"], "failed")
            self.assertNotIn("v5_sham", st)
            self.assertNotIn("N0_sham", st)
            self.assertEqual(st["N3_selftrim"], "done")

    def test_d5_one_rerun(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren(fail={"N1_selftrim", "N2_selftrim", "N3_selftrim"}))
            sp = Path(t) / "XOR3_11111" / "status.json"
            st = json.loads(sp.read_text())
            st["steps"]["N1_selftrim"]["status"] = "running"            # as if the machine stopped mid-run
            st["steps"]["N2_selftrim"]["status"] = "failed"
            sp.write_text(json.dumps(st))
            (Path(t) / "XOR3_11111" / "selftrim" / "N1").mkdir(parents=True)        # its partial output
            fake = FakeChildren()
            res = run(t, plan(seeds=[11111]), fake)
            steps = res["pairs"][0]["steps"]
            self.assertEqual(steps["N1_selftrim"], "done")               # rerun once
            self.assertEqual(steps["N2_selftrim"], "failed")             # a failure is final
            self.assertEqual(fake.calls, ["N1_selftrim"])
            st = json.loads(sp.read_text())
            self.assertEqual(st["reruns"]["N1_selftrim"]["first_attempt"]["status"], "interrupted")
            self.assertEqual(st["reruns"]["N1_selftrim"]["rerun"], 1)
            self.assertTrue((Path(t) / "XOR3_11111" / "selftrim" / "N1.interrupted1").is_dir())
            # a second interruption is final
            st["steps"]["N1_selftrim"]["status"] = "running"
            sp.write_text(json.dumps(st))
            fake = FakeChildren()
            res = run(t, plan(seeds=[11111]), fake)
            self.assertEqual(res["pairs"][0]["steps"]["N1_selftrim"], "interrupted")
            self.assertEqual(fake.calls, [])


def fake_env(kernel="k1", ngspice="n1"):
    static = dict(os=dict(kernel=kernel, pretty_name="u"), ngspice=dict(sha256=ngspice), pdk_commit="p")
    return dict(static=static, static_sha256=R.V6.sha_bytes(json.dumps([kernel, ngspice]).encode()), uptime_s=1.0)


class OrphanGuard(unittest.TestCase):
    def test_live_child_of_stale_step_refuses_resume(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            sp = Path(t) / "XOR3_11111" / "status.json"
            argv = [sys.executable, "-c", "import time; time.sleep(60)", "orphan-marker"]
            child = subprocess.Popen(argv, start_new_session=True)
            try:
                st = json.loads(sp.read_text())
                st["steps"]["N3_sham"].update(status="running", argv=argv)
                sp.write_text(json.dumps(st))
                before = sp.read_bytes()
                with self.assertRaises(SystemExit) as e:
                    run(t, plan(seeds=[11111]), FakeChildren())
                self.assertIn(f"XOR3_11111/N3_sham pid {child.pid}", str(e.exception))
                self.assertEqual(sp.read_bytes(), before)                # nothing changed
            finally:
                child.kill()
                child.wait()
            fake = FakeChildren()
            run(t, plan(seeds=[11111]), fake)                            # the orphan gone: an ordinary D-5 rerun
            self.assertEqual(fake.calls, ["N3_sham"])
            self.assertEqual(json.loads(sp.read_text())["reruns"]["N3_sham"]["rerun"], 1)

    def test_refused_resume_writes_nothing(self):
        """A live child, a kernel-only difference: cmd_run refuses before the preflight and set_env."""
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "out"
            d = root / "XOR3_11111"
            d.mkdir(parents=True)
            argv = [sys.executable, "-c", "import time; time.sleep(60)", "orphan-marker-2"]
            (d / "status.json").write_text(json.dumps(dict(steps=dict(D_sham=dict(status="running", argv=argv)))))
            (root / "ENV.json").write_text("{}")
            (root / "ENV_RESUMES.json").write_text("[]\n")
            before = {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}
            (Path(t) / "PLAN.json").write_text(json.dumps(plan(seeds=[11111])))
            called = []
            saved = (R.preflight.run, R.V6.E3.env, R.V6.E4.checks)
            R.preflight.run = lambda *a, **k: called.append("preflight")
            R.V6.E3.env = lambda *a, **k: called.append("env") or fake_env(kernel="k2")
            R.V6.E4.checks = lambda: {}
            child = subprocess.Popen(argv, start_new_session=True)
            try:
                with self.assertRaises(SystemExit) as e:
                    R.cmd_run("test", Path(t) / "PLAN.json", root)
            finally:
                child.kill()
                child.wait()
                R.preflight.run, R.V6.E3.env, R.V6.E4.checks = saved
            self.assertIn("still alive", str(e.exception))
            self.assertEqual(called, [])
            self.assertEqual({f: f.read_bytes() for f in root.rglob("*") if f.is_file()}, before)

    def test_live_pids(self):
        self.assertEqual(R.live_pids(None), [])
        self.assertEqual(R.live_pids(["no-such-command-xyz"]), [])


class EnvResumesPublished(unittest.TestCase):
    def test_no_resume_nothing_published(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            pub = Path(t) / "PUBLISHED"
            self.assertEqual(sorted(pub.glob("*/env/*")), [])

    def test_resume_before_n2_published_with_n2(self):
        with tempfile.TemporaryDirectory() as t:
            run(t, plan(seeds=[11111]), FakeChildren())
            pub, sp = Path(t) / "PUBLISHED", Path(t) / "XOR3_11111" / "status.json"
            for k in ("N2", "N3", "result"):                            # as if the machine stopped during N2
                R.shutil.rmtree(pub / k)
            st = json.loads(sp.read_text())
            st["steps"]["N2_selftrim"]["status"] = "running"
            sp.write_text(json.dumps(st))
            entry = dict(static_sha256="b" * 64, kernel_change=dict(old="k1", new="k2",
                                                                    stale_steps=["XOR3_11111/N2_selftrim"]))
            (Path(t) / "ENV_RESUMES.json").write_text(json.dumps([entry]))
            fake = FakeChildren()
            run(t, plan(seeds=[11111]), fake)
            self.assertEqual(fake.calls, ["N2_selftrim"])
            self.assertFalse((pub / "N1" / "env").exists())
            for k in ("N2", "N3", "result"):
                got = json.loads((pub / k / "env" / f"ENV_RESUMES.{k}.json").read_text())
                self.assertEqual(got[-1]["kernel_change"]["new"], "k2")
            st = json.loads(sp.read_text())
            self.assertEqual(st["reruns"]["N2_selftrim"]["rerun"], 1)
            self.assertTrue((pub / "N2" / "XOR3_11111" / "status" / "N2.json").is_file())


class KernelResume(unittest.TestCase):
    """D-5: a resume on another host kernel (campaign_v7.set_env)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.camp = dict(mode="rehearsal")
        self.saved = (R.V6.E3.env, R.V6.E4.checks)
        R.V6.E4.checks = lambda: {}
        self.use(fake_env())
        R.set_env({}, self.root, self.camp)                            # the first start writes ENV.json
        self.env_bytes = (self.root / "ENV.json").read_bytes()

    def tearDown(self):
        R.V6.E3.env, R.V6.E4.checks = self.saved
        self.tmp.cleanup()

    def use(self, e):
        R.V6.E3.env = lambda plan_raw: dict(e, campaign=None)

    def stale(self, status="running"):
        d = self.root / "XOR3_11111"
        d.mkdir(exist_ok=True)
        (d / "status.json").write_text(json.dumps(dict(steps=dict(calib=dict(status="done"),
                                                                  D_sham=dict(status=status)))))

    def test_kernel_only_on_resume_accepted_and_recorded(self):
        self.stale()
        self.use(fake_env(kernel="k2"))
        sha = R.set_env({}, self.root, self.camp)
        self.assertEqual(sha, R.V6.sha(self.root / "ENV.json"))
        self.assertEqual((self.root / "ENV.json").read_bytes(), self.env_bytes)          # left as first written
        log = json.loads((self.root / "ENV_RESUMES.json").read_text())
        kc = log[-1]["kernel_change"]
        self.assertEqual((kc["old"], kc["new"], kc["stale_steps"]), ("k1", "k2", ["XOR3_11111/D_sham"]))
        self.assertEqual(kc["static_sha256_old"], fake_env()["static_sha256"])
        self.assertEqual(kc["static_sha256_new"], fake_env(kernel="k2")["static_sha256"])
        self.assertIn("at", log[-1])

    def test_kernel_only_without_stale_step_refused(self):
        self.stale(status="done")
        self.use(fake_env(kernel="k2"))
        with self.assertRaises(SystemExit) as e:
            R.set_env({}, self.root, self.camp)
        self.assertIn("mixed environment", str(e.exception))
        self.assertFalse((self.root / "ENV_RESUMES.json").exists())

    def test_kernel_and_other_field_refused(self):
        self.stale()
        self.use(fake_env(kernel="k2", ngspice="n2"))
        with self.assertRaises(SystemExit) as e:
            R.set_env({}, self.root, self.camp)
        self.assertIn("mixed environment", str(e.exception))
        self.assertFalse((self.root / "ENV_RESUMES.json").exists())

    def test_static_diff(self):
        self.assertEqual(R.static_diff(fake_env()["static"], fake_env(kernel="k2", ngspice="n2")["static"]),
                         ["ngspice/sha256", "os/kernel"])


class GitRuns(unittest.TestCase):
    def test_record_barrier_publications(self):
        import os
        import subprocess
        env = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        os.environ.update(env)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
            g("init", "-q", "--bare", str(t / "r.git"), cwd=t)
            g("init", "-q", str(t / "s"), cwd=t)
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            base = g("rev-parse", "HEAD", cwd=t / "s")
            res = run(t / "out", plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=base),
                      FakeChildren(fail={"D_sham"}), publisher=R.GitPublisher)
            self.assertEqual(res["job_errors"], [])
            log = json.loads((t / "out" / "results_log.json").read_text())
            self.assertEqual([x["kind"] for x in log], ["stage_d", "N0", "N1", "N2", "N3", "result"])
            rec = json.loads((t / "out" / "RECORD.json").read_text())
            self.assertEqual(rec["seeds"][0]["arms"]["sham"]["status"], "failed")
            self.assertTrue(rec["seeds"][0]["arms"]["sham"]["cause"].startswith("D_sham failed"))
            self.assertEqual(rec["seeds"][0]["reruns"], {})
            self.assertEqual(rec["env_resumes"], [])
            refs = g("ls-remote", str(t / "r.git"), cwd=t)
            self.assertIn("evidence/campaign-v7-rehearsal-records-K01", refs)
            self.assertIn("evidence/campaign-v7-rehearsal-K01", refs)


LOCAL = __import__("re").compile(r"(?<![\w.$])/(tmp|home|root|opt|usr|var)/")


class NoLocalPaths(unittest.TestCase):
    def test_neutral(self):
        roots = [("/x/out", "$OUTROOT"), ("/x/out", "$OUTROOT"), ("/kit", "$KIT_TREE"), ("/x", "$REPO")]
        got = R.neutral(dict(a=["/x/out/P/D", "inverters=/x/out/i.json", "/kit", "research/kit", "/kitten", "/x/y"],
                             b={"c": "/x/outside"}, n=3), roots)
        self.assertEqual(got, dict(a=["$OUTROOT/P/D", "inverters=$OUTROOT/i.json", "$KIT_TREE", "research/kit",
                                      "/kitten", "$REPO/y"], b={"c": "$REPO/outside"}, n=3))

    def test_published_files_show_no_local_path(self):
        """A fake-network e2e with a D-5 rerun (a first attempt's absolute argv in status and RECORD): no blob of the
        record or results commits names OUTROOT, the repo, the interpreter or any /tmp, /home, /root, /opt, /usr,
        /var path."""
        import os
        import subprocess
        env = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        os.environ.update(env)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            g = lambda *a, cwd=t: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True).stdout
            g("init", "-q", "--bare", str(t / "r.git"))
            g("init", "-q", str(t / "s"))
            (t / "s" / "README").write_text("x")
            g("add", "README", cwd=t / "s")
            g("commit", "-q", "-m", "base", cwd=t / "s")
            g("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")
            base = g("rev-parse", "HEAD", cwd=t / "s").decode().strip()
            pd = t / "out" / "XOR3_11111"
            pd.mkdir(parents=True)
            first = [R.PY, "-B", str(R.HERE / "arms.py"), "stage_d", "sham", str(pd / "calib" / "PLAN.json"),
                     str(R.LN / "specs" / "xor3.json"), str(pd / "sham" / "D"), "11111", f"inverters={pd}/inv/x.json"]
            (pd / "status.json").write_text(json.dumps(dict(tag="XOR3", seed=11111, group="XOR3", steps={
                "D_sham": dict(argv=first, started="t0", status="running")})))
            res = run(t / "out", plan(mode="rehearsal", seeds=[11111], remote=str(t / "r.git"), base=base,
                                      kit_tree=str(t / "kit"), noise_tree=str(t / "noise")),
                      FakeChildren(), publisher=R.GitPublisher)
            self.assertEqual(res["job_errors"], [])
            rec = json.loads((t / "out" / "RECORD.json").read_text())
            fa = rec["seeds"][0]["reruns"]["D_sham"]["first_attempt"]["argv"]
            self.assertEqual(fa[0], "$PY")
            self.assertEqual(fa[2], "$REPO/research/campaign-v7/arms.py")
            self.assertEqual(fa[-1], "inverters=$OUTROOT/XOR3_11111/inv/x.json")
            self.assertEqual(json.loads((pd / "status.json").read_text())["reruns"]["D_sham"]["first_attempt"]["argv"],
                             first)                                   # the local status keeps the absolute argv
            bad = [str(t), str(t.resolve()), str(R.HERE.parent.parent), R.PY]
            hits, n = [], 0
            for ref in g("for-each-ref", "--format=%(refname)", "refs/heads/evidence", cwd=t / "r.git").decode().split():
                for c in g("rev-list", ref, "^" + base, cwd=t / "r.git").decode().split():
                    for f in g("diff-tree", "--no-commit-id", "-r", "--name-only", c, cwd=t / "r.git").decode().split():
                        blob = g("show", f"{c}:{f}", cwd=t / "r.git").decode(errors="replace")
                        n += 1
                        if LOCAL.search(blob) or any(b in blob for b in bad):
                            hits.append(f)
            self.assertGreater(n, 20)
            self.assertEqual(sorted(set(hits)), [])


if __name__ == "__main__":
    unittest.main()
