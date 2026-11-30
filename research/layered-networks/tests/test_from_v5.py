"""Campaign v6: from_v5.py against the originals. The originals, launch_v5.py and analysis_v5.py of b68fcccc, are loaded
from that commit's blobs (git show), not from files in the tree, and every kept function is run on the same inputs in
both: identical outputs, identical refusals, identical CHECKS.json. Subprocesses (stage_d6 predict, stage_d7 augment,
the chain-check replay) are replaced by the same fakes in both.

  python -B tests/test_from_v5.py
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
TOP = HERE.parent.parent
sys.path.insert(0, str(HERE))
import analysis  # noqa: E402
import campaign as CP  # noqa: E402
import from_v5 as NEW  # noqa: E402
import stage_d  # noqa: E402

ORIGIN = "b68fcccc"


def original(name):
    """The module NAME.py of ORIGIN, executed from its blob as if it sat in this folder (its HERE is this folder)."""
    src = subprocess.run(["git", "-C", str(TOP), "show", f"{ORIGIN}:research/layered-networks/{name}.py"],
                         capture_output=True, text=True, check=True).stdout
    m = types.ModuleType(f"{name}_{ORIGIN}")
    m.__file__ = str(HERE / f"{name}.py")
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


OLD_L = original("launch_v5")
OLD_A = original("analysis_v5")


def outcome(fn, *a, **k):
    try:
        return ("value", fn(*a, **k))
    except SystemExit as e:
        return ("refused", str(e))


class Launcher(unittest.TestCase):
    def test_raw_without_date(self):
        cases = [b"a\nDate: x\nb", b"Date: x\nb", b"a\nb", b"a\nDate: 1\nDate: 2\nb", b"a\nDate: x", b"", b"Date:\n"]
        for b in cases:
            self.assertEqual(outcome(NEW.raw_without_date, b), outcome(OLD_L.raw_without_date, b), b)

    def test_raw_sha256_without_date(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "replay.raw"
            for b in (b"head\nDate: Mon\nbody", b"no date line"):
                f.write_bytes(b)
                self.assertEqual(outcome(NEW.raw_sha256_without_date, f), outcome(OLD_L.raw_sha256_without_date, f))

    def test_container_id_and_uptime(self):
        self.assertEqual(NEW.container_id("campaign"), OLD_L.container_id("campaign"))
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "boot"
            f.write_text("fake-boot-id\n")
            with mock.patch.dict("os.environ", {NEW.TEST_BOOT_ID_ENV: str(f)}):
                self.assertEqual(NEW.container_id("test"), OLD_L.container_id("test"))
                self.assertEqual(NEW.container_id("campaign"), OLD_L.container_id("campaign"))   # ignored there
        self.assertIn(NEW.uptime_s(), {OLD_L.uptime_s(), NEW.uptime_s()})

    def checks(self, fn, *, env_ok, chaincheck, campaign_mode, replay=None):
        """CHECKS.json and the outcome of FN in a fresh root, with a fixed clock and a fake replay."""
        def run(args, **k):
            if replay is None:
                return subprocess.run(args, **k)
            d = Path(args[-1])
            d.mkdir(parents=True, exist_ok=True)
            for n, b in replay.items():
                (d / n).write_bytes(b)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with tempfile.TemporaryDirectory() as t, \
                mock.patch.object(CP, "now", lambda: "2026-01-01T00:00:00Z"), \
                mock.patch.object(CP.E4, "checks", lambda: dict(env=dict(ok=env_ok))), \
                mock.patch("subprocess.run", run):
            kw = dict(chaincheck=chaincheck) if chaincheck else {}
            res = outcome(fn, t, kw, "campaign" if campaign_mode else "test", campaign_mode)
            log = json.loads((Path(t) / "CHECKS.json").read_text())
            text = json.dumps(log, sort_keys=True).replace(t, "<root>")
        return res[0], str(res[1]).replace(t, "<root>"), text

    def test_blocking_checks(self):
        cases = [dict(env_ok=True, chaincheck=None, campaign_mode=False),
                 dict(env_ok=True, chaincheck=None, campaign_mode=True),
                 dict(env_ok=False, chaincheck=None, campaign_mode=False),
                 dict(env_ok=True, chaincheck="/x", campaign_mode=True,
                      replay={"replay.json": b"{}", "replay.raw": b"a\nDate: now\nb"}),
                 dict(env_ok=True, chaincheck="/x", campaign_mode=True, replay={"replay.raw": b"two\nDate: 1\nDate: 2"})]
        for c in cases:
            with mock.patch.object(NEW.socket, "gethostname", lambda: "host"), \
                    mock.patch.object(OLD_L.socket, "gethostname", lambda: "host"), \
                    mock.patch.object(NEW, "uptime_s", lambda: "up"), mock.patch.object(OLD_L, "uptime_s", lambda: "up"):
                self.assertEqual(self.checks(NEW.blocking_checks, **c), self.checks(OLD_L.blocking_checks, **c), c)


class Regeneration(unittest.TestCase):
    """regenerate_v5 on a synthetic instance: every early refusal, and the subprocess path with fake predict/augment."""

    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.name = "XOR3_11111"
        d = self.t / self.name
        for sub in ("D", "V5", "seal", "inv"):
            (d / sub).mkdir(parents=True)
        self.dpred = dict(tag="XOR3", seed=11111, code={"stage_d6.py": "a" * 64, "x.py": "b" * 64}, kernel="k" * 64,
                          words={"w": 1})
        self.sealed = dict(self.dpred, code=dict(self.dpred["code"], **{"stage_d7.py": "c" * 64}), v5={"eligible": True})
        self.write()
        (d / "D" / "record.json").write_text("{}\n")
        (d / "D" / "overlay_d.json").write_text("{}\n")
        (d / "inv" / "inverter_gate.json").write_text("{}\n")
        self.plan = dict(groups=dict(XOR3=dict(spec="specs/xor3.json")))
        self.status = dict(group="XOR3", env_sha256="e" * 64)

    def write(self, dpred=None, sealed=None, v5file=None):
        d = self.t / self.name
        (d / "D" / "prediction.json").write_bytes(stage_d.canon(dpred or self.dpred))
        s = stage_d.canon(sealed or self.sealed)
        (d / "seal" / f"{self.name}.json").write_bytes(s)
        (d / "V5" / "prediction.json").write_bytes(v5file if v5file is not None else s)

    def root(self):
        R = analysis.Root(self.t)
        R.anchored = {str(p.relative_to(self.t)): "x" for p in self.t.rglob("*") if p.is_file()}
        return R

    def run_both(self, predict=None, augment=None):
        """(new, old) outcomes, with the same fake subprocess for both."""
        calls = []

        def run(args, **k):
            calls.append([str(a) for a in args])
            out = Path(args[5] if "predict" in [str(a) for a in args] else args[6])
            if "predict" in [str(a) for a in args]:
                rc, b = predict if predict else (0, stage_d.canon(self.dpred))
                if b is not None:
                    (out / "prediction.json").write_bytes(b)
            else:
                rc, b = augment if augment else (0, stage_d.canon(self.sealed))
                if b is not None:
                    out.mkdir(parents=True, exist_ok=True)
                    (out / "prediction.json").write_bytes(b)
            return types.SimpleNamespace(returncode=rc, stdout="", stderr="boom" if rc else "")
        res = []
        for fn in (NEW.regenerate_v5, OLD_A.regenerate_v5):
            with mock.patch("subprocess.run", run):
                res.append(outcome(fn, self.root(), self.name, self.plan, self.status, "/kb",
                                   f"{self.name}/seal/{self.name}.json"))
        return res, calls

    def test_early_refusals(self):
        no_kernel = {k: v for k, v in self.sealed.items() if k != "kernel"}
        no_d6 = dict(self.sealed, code={k: v for k, v in self.sealed["code"].items() if k != "stage_d6.py"})
        no_v5 = {k: v for k, v in self.sealed.items() if k != "v5"}
        other = dict(self.sealed, words={"w": 2})
        for sealed in (no_kernel, no_d6, no_v5, other):
            self.write(sealed=sealed)
            (new, old), calls = self.run_both()
            self.assertEqual(new, old, sealed)
            self.assertFalse(new[1][0])
            self.assertEqual(calls, [])
        self.write()
        (self.t / self.name / "D" / "record.json").unlink()
        (new, old), _ = self.run_both()
        self.assertEqual(new, old)

    def test_subprocess_path(self):
        cases = [dict(), dict(predict=(1, None)), dict(predict=(0, stage_d.canon(dict(self.dpred, words={"w": 9})))),
                 dict(augment=(1, None)), dict(augment=(0, stage_d.canon(dict(self.sealed, v5={"eligible": False}))))]
        for c in cases:
            (new, old), calls = self.run_both(**c)
            self.assertEqual(new, old, c)
        (new, old), calls = self.run_both()
        self.assertEqual(new, ("value", (True, None)))
        self.assertTrue(any("predict" in x for x in calls) and any("augment" in x for x in calls))
        self.write(v5file=b"different\n")
        (new, old), _ = self.run_both()
        self.assertEqual(new, old)
        self.assertEqual(new, ("value", (False, "V5/prediction.json differs from its seal")))

    def test_same_environment_passed(self):
        envs = []

        def run(args, **k):
            envs.append(k.get("env"))
            return types.SimpleNamespace(returncode=1, stdout="", stderr="x")
        for fn in (NEW.regenerate_v5, OLD_A.regenerate_v5):
            with mock.patch("subprocess.run", run):
                fn(self.root(), self.name, self.plan, self.status, "/kb", f"{self.name}/seal/{self.name}.json")
        self.assertEqual(envs[0], envs[1])
        self.assertEqual(envs[0]["LAYERED_KERNEL_BUILD"], "/kb")


if __name__ == "__main__":
    unittest.main(verbosity=1)
