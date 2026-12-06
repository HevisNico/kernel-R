"""Campaign v7: the blocking preflight (preflight.py, draft C.8). Local git repositories only, no simulation.

  python -B tests/test_preflight.py
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import campaign_v7 as R  # noqa: E402
import preflight as PF  # noqa: E402
import records_v7 as RC  # noqa: E402
from test_campaign_v7 import FakeChildren, plan, run  # noqa: E402

ENV = dict(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
os.environ.update(ENV)


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def repo(path, files):
    path.mkdir(parents=True)
    git("init", "-q", str(path), cwd=path.parent)
    for rel, txt in files.items():
        (path / rel).parent.mkdir(parents=True, exist_ok=True)
        (path / rel).write_text(txt)
    git("add", "-A", cwd=path)
    git("commit", "-q", "-m", "c", cwd=path)
    return git("rev-parse", "HEAD", cwd=path)


def env_ok():
    return {k: dict(ok=True, want=1, got=1) for k in ("numpy", "ngspice", "pdk", "lean", "lean_binary", "python")}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.t = Path(self.tmp.name)
        self.pdk = repo(t / "pdk", {"models/a.spice": "m"})
        self.kit = repo(t / "kit", {"research/circuit/inverter/instances/n0.json": "{}"})
        self.noise = repo(t / "noise", {"research/layered-networks/noise4_budget.json": "{}"})
        for tree in ("kit", "noise"):
            (t / tree / "research" / "circuit").mkdir(parents=True, exist_ok=True)
            os.symlink(t / "pdk", t / tree / "research" / "circuit" / "pdk")
        git("init", "-q", "--bare", str(t / "r.git"), cwd=t)
        self.base = repo(t / "s", {"README": "x"})
        git("push", "-q", str(t / "r.git"), "HEAD:refs/heads/main", cwd=t / "s")

    def tearDown(self):
        self.tmp.cleanup()

    def plan(self, **kw):
        return plan(**dict(dict(mode="rehearsal", seeds=[11111], kit_tree=str(self.t / "kit"), kit_commit=self.kit,
                                noise_tree=str(self.t / "noise"), noise_commit=self.noise, remote=str(self.t / "r.git"),
                                base=self.base), **kw))

    def refs(self):
        return git("ls-remote", str(self.t / "r.git"), cwd=self.t).splitlines()


class Items(Fixture):
    def test_all_pass(self):
        its = PF.items(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.assertEqual(PF.failing(its), [])
        self.assertTrue(its["kit.files"]["got"]["research/circuit/inverter/instances"])

    def test_missing_pdk_link_caught(self):
        (self.t / "kit" / "research" / "circuit" / "pdk").unlink()
        its = PF.items(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.assertEqual(PF.failing(its), ["kit.pdk"])
        self.assertFalse(its["kit.pdk"]["linked"])
        with self.assertRaises(PF.Refused) as e:
            PF.run(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.assertIn("kit.pdk", str(e.exception))
        self.assertFalse((self.t / "out" / PF.PREFLIGHT).exists())

    def test_wrong_commit_dirty_tree_env_disk(self):
        (self.t / "noise" / "research" / "layered-networks" / "noise4_budget.json").write_text("changed")
        bad_env = lambda: dict(env_ok(), ngspice=dict(ok=False, want="a", got="b"))
        its = PF.items(self.plan(kit_commit="0" * 40, disk_guard_gb=10 ** 9), self.t / "out", bad_env, self.pdk, "test")
        self.assertEqual(PF.failing(its), ["disk", "env.ngspice", "kit.commit", "noise.commit"])
        self.assertFalse(its["noise.commit"]["clean"])

    def test_pdk_wrong_commit(self):
        its = PF.items(self.plan(), self.t / "out", env_ok, "f" * 40, "test")
        self.assertEqual(PF.failing(its), ["kit.pdk", "noise.pdk"])

    def test_recorded_once(self):
        a = PF.run(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        b = PF.run(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.assertEqual(a, b)
        self.assertEqual(len((self.t / "out" / PF.LOG).read_text().splitlines()), 2)


class Driver(Fixture):
    def test_preflight_failure_runs_and_publishes_nothing(self):
        (self.t / "kit" / "research" / "circuit" / "pdk").unlink()
        p = self.plan()
        (self.t / "PLAN.json").write_text(json.dumps(p))
        called = []
        saved = (R.V6.set_env, R.V6.build_kernel, R.V6.run_child, PF.env_checks)
        R.V6.set_env = R.V6.build_kernel = R.V6.run_child = lambda *a, **k: called.append(a)
        PF.env_checks = env_ok
        saved_pdk = PF.pdk_commit
        PF.pdk_commit = lambda: self.pdk
        try:
            with self.assertRaises(SystemExit) as e:
                R.cmd_run("test", self.t / "PLAN.json", self.t / "out")
        finally:
            R.V6.set_env, R.V6.build_kernel, R.V6.run_child, PF.env_checks = saved
            PF.pdk_commit = saved_pdk
        self.assertIn("preflight fails: kit.pdk", str(e.exception))
        self.assertEqual(called, [])
        self.assertEqual(sorted(x.name for x in (self.t / "out").iterdir()), [PF.LOG])
        self.assertEqual([r.split()[1] for r in self.refs()], ["refs/heads/main"])

    def test_step_failure_after_preflight_is_recorded(self):
        p = self.plan()
        PF.run(p, self.t / "out", env_ok, self.pdk, "test")
        res = run(self.t / "out", p, FakeChildren(fail={"D_sham"}), publisher=R.GitPublisher)
        self.assertEqual(res["job_errors"], [])
        rec = json.loads((self.t / "out" / "RECORD.json").read_text())
        self.assertEqual(rec["seeds"][0]["arms"]["sham"]["status"], "failed")
        pf = (self.t / "out" / PF.PREFLIGHT).read_bytes()
        self.assertEqual(rec["preflight_sha256"], R.V6.sha_bytes(pf))
        rb, _ = RC.branches("rehearsal", "K01")
        got = git("--git-dir", str(self.t / "r.git"), "show", f"{rb}:{RC.record_dir('K01')}/PREFLIGHT.json", cwd=self.t)
        self.assertEqual(got.encode() + b"\n", pf)


class RecordWithPreflight(Fixture):
    def setUp(self):
        super().setUp()
        sys.path.insert(0, str(HERE))
        from test_records_v7 import make_pair
        self.pair = make_pair(self.t / "out", 11111)
        self.dirs = {self.pair["dir"].name: self.pair["dir"]}
        self.pf = self.t / "out" / PF.PREFLIGHT
        self.pf.write_text('{"ok": true}\n')
        self.rec = RC.record("rehearsal", "K01", self.base, "a" * 64, [self.pair], R.V6.sha_bytes(self.pf.read_bytes()))
        self.rb, _ = RC.branches("rehearsal", "K01")
        self.out = self.t / "out" / "record_push.json"
        RC.push_record(str(self.t / "r.git"), self.rb, self.base, self.rec, self.dirs, self.out, self.pf)
        self.out.unlink()                                               # as at a resume before the push was noted

    def test_equal_record_continues(self):
        RC.push_record(str(self.t / "r.git"), self.rb, self.base, self.rec, self.dirs, self.out, self.pf)
        self.assertTrue(json.loads(self.out.read_text())["adopted"])

    def test_differing_record_refuses(self):
        self.pf.write_text('{"ok": true, "at": "later"}\n')
        with self.assertRaises(SystemExit) as e:
            RC.push_record(str(self.t / "r.git"), self.rb, self.base, self.rec, self.dirs, self.out, self.pf)
        self.assertIn("PREFLIGHT.json", str(e.exception))
        self.assertIn("one record commit per machine", str(e.exception))


class NeutralOutroot(Fixture):
    """Campaign mode: OUTROOT is exactly PF.OUTROOT (pointed at a temporary folder here); test mode may override it."""

    def setUp(self):
        super().setUp()
        self.saved = PF.OUTROOT
        PF.OUTROOT = str((self.t / "srv" / "campaign-v7" / "out").resolve())
        its = PF.items(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.kw = dict(pins=dict(kit=its["kit.files"]["got"], noise=its["noise.files"]["got"]),   # pinned as they are
                       freeze=self.kit, code=self.t / "kit")       # a clean tree at its pinned commit stands for the code

    def tearDown(self):
        PF.OUTROOT = self.saved
        super().tearDown()

    def test_campaign_mode_refuses_another_outroot(self):
        with self.assertRaises(PF.Refused) as e:
            PF.run(self.plan(), self.t / "out", env_ok, self.pdk, "campaign", **self.kw)
        msg = str(e.exception)
        self.assertIn("preflight fails: outroot", msg)                # the only failing item
        self.assertIn(f"campaign mode requires exactly {PF.OUTROOT}", msg)
        self.assertIn("not a symlink", msg)
        self.assertIn("nothing was run or published", msg)
        self.assertFalse((self.t / "out" / PF.PREFLIGHT).exists())
        self.assertEqual(sorted(x.name for x in (self.t / "out").iterdir()), [PF.LOG])

    def test_campaign_mode_refuses_a_symlink_to_the_fixed_path(self):
        real = self.t / "disk" / "out"
        real.mkdir(parents=True)
        Path(PF.OUTROOT).parent.mkdir(parents=True)
        Path(PF.OUTROOT).symlink_to(real)                          # resolves elsewhere: refused
        with self.assertRaises(PF.Refused):
            PF.run(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **self.kw)

    def test_campaign_mode_at_the_fixed_path(self):
        doc = PF.run(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **self.kw)
        self.assertTrue(doc["ok"])
        self.assertEqual((doc["mode"], doc["outroot_policy"]), ("campaign", "fixed"))
        self.assertEqual(doc["items"]["outroot"]["got"], "the fixed path")

    def test_test_mode_override_is_recorded(self):
        doc = PF.run(self.plan(), self.t / "out", env_ok, self.pdk, "test")
        self.assertTrue(doc["ok"])
        self.assertEqual((doc["mode"], doc["outroot_policy"]), ("test", "test-override"))
        on_disk = json.loads((self.t / "out" / PF.PREFLIGHT).read_text())
        self.assertEqual(on_disk["outroot_policy"], "test-override")
        self.assertNotIn(str(self.t / "out"), json.dumps(on_disk))   # the override path is not recorded
        self.assertEqual(PF.run(self.plan(), PF.OUTROOT, env_ok, self.pdk, "test")["outroot_policy"], "fixed")

    def test_tree_pins_and_freeze_commit(self):
        k = self.kw
        PF.run(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **k)        # all pinned: passes
        bad_pins = dict(k, pins=dict(k["pins"], kit={r: "0" * 64 for r in k["pins"]["kit"]}))
        its = PF.items(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **bad_pins)
        self.assertEqual(PF.failing(its), ["kit.files"])                           # a sha256 off its pin
        its = PF.items(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **dict(k, freeze="f" * 40))
        self.assertEqual(PF.failing(its), ["code.freeze"])                         # not the freeze commit
        (self.t / "kit" / "research/circuit/inverter/instances/n0.json").write_text("[]")   # a tracked file changed
        its = PF.items(self.plan(), PF.OUTROOT, env_ok, self.pdk, "campaign", **k)
        self.assertIn("code.freeze", PF.failing(its))
        its = PF.items(self.plan(), self.t / "out", env_ok, self.pdk, "test", pins={}, freeze=None)
        self.assertNotIn("code.freeze", PF.failing(its))                           # test mode: no pin needed
        self.assertNotIn("kit.files", PF.failing(its))

    def test_driver_campaign_mode_refuses_before_anything_runs(self):
        p = self.plan(d4_bound="0.006")                          # campaign mode needs P-11
        (self.t / "PLAN.json").write_text(json.dumps(p))
        called = []
        saved = (R.V6.set_env, R.V6.build_kernel, R.V6.run_child, PF.env_checks, PF.pdk_commit, R.placeholders_missing)
        R.V6.set_env = R.V6.build_kernel = R.V6.run_child = lambda *a, **k: called.append(a)
        PF.env_checks, PF.pdk_commit, R.placeholders_missing = env_ok, (lambda: self.pdk), (lambda: [])
        try:
            with self.assertRaises(SystemExit) as e:
                R.cmd_run("campaign", self.t / "PLAN.json", self.t / "out")
        finally:
            R.V6.set_env, R.V6.build_kernel, R.V6.run_child, PF.env_checks, PF.pdk_commit, R.placeholders_missing = saved
        self.assertIn("outroot (want", str(e.exception))
        self.assertEqual(called, [])


class FreezeCommit(unittest.TestCase):
    """C.8: campaign mode runs at the freeze commit or its completion commit (only PLACEHOLDERS.json changed)."""

    def test_completion_commit_rule(self):
        with tempfile.TemporaryDirectory() as t:
            c = Path(t) / "code"
            freeze = repo(c, {PF.COMPLETION_PATH: "{}", "research/campaign-v7/analysis_v7.py": "x = 1\n"})
            self.assertEqual(PF.code_item("campaign", freeze, c)["ok"], True)                 # at the freeze commit
            (c / PF.COMPLETION_PATH).write_text('{"freeze_commit": "%s"}' % freeze)
            git("commit", "-q", "-am", "completion", cwd=c)
            it = PF.code_item("campaign", freeze, c)
            self.assertTrue(it["ok"], it)                                                     # the completion commit
            (c / "research/campaign-v7/draws").mkdir()
            (c / "research/campaign-v7/draws/DRAW_CAMPAIGN.json").write_text("{}")
            git("add", "-A", cwd=c)
            git("commit", "-q", "-m", "draw", cwd=c)
            self.assertTrue(PF.code_item("campaign", freeze, c)["ok"])                       # plus draws/*: allowed
            top = PF.head_clean(c)[0]
            git("checkout", "-q", freeze, cwd=c)
            git("commit", "-q", "--allow-empty", "-m", "empty", cwd=c)
            self.assertEqual(PF.freeze_ok(c, freeze, PF.head_clean(c)[0]), (True, None))      # an empty diff: equal
            git("checkout", "-q", top, cwd=c)
            self.assertFalse(PF.completion_path("research/campaign-v7/draws/sub/x.json"))
            self.assertFalse(PF.completion_path("research/campaign-v7/OPEN_ITEMS.md"))
            (c / "research/campaign-v7/analysis_v7.py").write_text("x = 2\n")
            it = PF.code_item("campaign", freeze, c)
            self.assertFalse(it["ok"])                                                        # a dirty tree
            self.assertFalse(it["clean"])
            git("commit", "-q", "-am", "code change", cwd=c)
            it = PF.code_item("campaign", freeze, c)
            self.assertFalse(it["ok"])                                                        # another file changed
            self.assertIn("analysis_v7.py", it["why"])
            self.assertFalse(PF.code_item("campaign", "e" * 40, c)["ok"])                     # an unknown freeze commit
            self.assertTrue(PF.code_item("test", None, c)["ok"])                              # test mode, no pin


if __name__ == "__main__":
    unittest.main()
