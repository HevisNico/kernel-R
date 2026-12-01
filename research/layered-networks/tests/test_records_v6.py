"""Campaign v6: records_v6.py on a local bare remote. No simulation.

  python -B tests/test_records_v6.py
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import records_v6 as RV  # noqa: E402


def g(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class Records(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.remote = self.t / "remote.git"
        g("init", "-q", "--bare", str(self.remote), cwd=self.t)
        g("config", "uploadpack.allowAnySHA1InWant", "true", cwd=self.remote)
        src = self.t / "src"
        g("init", "-q", str(src), cwd=self.t)
        for k, v in (("user.email", "none"), ("user.name", "test")):
            g("config", k, v, cwd=src)
        (src / "DRAW.json").write_text("{}\n")
        g("add", ".", cwd=src)
        g("commit", "-q", "-m", "draw result", cwd=src)
        self.base = g("rev-parse", "HEAD", cwd=src)
        g("push", "-q", str(self.remote), "HEAD:refs/heads/main", cwd=src)
        self.root = self.t / "root"
        self.inst = {}
        for name, done in (("XOR3_11111", True), ("NOT1_22222", False)):
            d = self.root / name
            self.inst[name] = d
            if done:
                for rel in ("deck.spice", "inv/inverter_gate.json", "D/record.json", "D/prediction.json",
                            "V5/prediction.json", "seal/SHA256SUMS", "seal/MANIFEST.json"):
                    (d / rel).parent.mkdir(parents=True, exist_ok=True)
                    (d / rel).write_text(f"{name} {rel}\n")
            else:                                    # a failed stage D still leaves its files (the simulator stopped)
                for rel in ("deck.spice", "D/record.json", "D/prediction.json", "D/fit_d.json", "D/cost_d.json"):
                    (d / rel).parent.mkdir(parents=True, exist_ok=True)
                    (d / rel).write_text(f"{name} {rel}\n")
        pred = dict(eligible_K0=True, room_K3=False, v5=dict(eligibility=dict(eligible=True), designated_noisy=True))
        self.rec = RV.record("rehearsal2", "K01", self.base, "p" * 64, [
            dict(instance="XOR3_11111", group="XOR3", seed=11111, dir=self.inst["XOR3_11111"], stage_d_done=True,
                 cause=None, prediction=pred),
            dict(instance="NOT1_22222", group="NOT1", seed=22222, dir=self.inst["NOT1_22222"], stage_d_done=False,
                 cause="D failed: exit 1", prediction=None)])
        self.rb, self.xb = RV.branches("rehearsal2", "K01")
        self.rp, self.log = self.root / "record_push.json", self.root / "results_log.json"

    def stage_d_push(self):
        files = {f"{r['instance']}/{rel}": self.inst[r["instance"]] / rel for r in self.rec["instances"] for rel in r["files"]}
        return RV.push_results(self.remote, self.xb, self.base, "K01", "stage_d", files, self.log)

    def test_names(self):
        self.assertEqual(RV.branches("campaign", "K07"), ("evidence/campaign-v6-records-K07", "evidence/campaign-v6-K07"))
        self.assertEqual(self.rb, "evidence/campaign-v6-rehearsal2-records-K01")

    def test_record_lists_every_instance(self):
        rows = {r["instance"]: r for r in self.rec["instances"]}
        self.assertEqual(rows["NOT1_22222"]["status"], "failed")
        self.assertEqual(sorted(rows["NOT1_22222"]["files"]), ["D/cost_d.json", "D/fit_d.json", "D/prediction.json",
                                                               "D/record.json", "deck.spice"])
        self.assertEqual(rows["XOR3_11111"]["designated_noisy"], True)
        self.assertEqual(len(rows["XOR3_11111"]["files"]), 7)

    def test_barrier_and_append_only(self):
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertFalse(ok)
        commit = RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertFalse(ok)
        self.assertIn("stage D files are not pushed", why)
        self.stage_d_push()
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertTrue(ok, why)
        # the record commit holds the prediction files and RECORD.json, one commit above the base
        pub = RV.public_record(self.remote, self.rb, "K01")
        self.assertEqual(pub[0], commit)
        self.assertEqual(pub[2], [self.base])
        self.assertEqual(pub[1], self.rec)
        with tempfile.TemporaryDirectory() as w:
            g("init", "-q", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.rb}", cwd=w)
            names = g("ls-tree", "-r", "--name-only", "FETCH_HEAD", cwd=w).split()
        top = "research/layered-networks/campaign-v6/records/K01"
        self.assertEqual(sorted(names), ["DRAW.json", f"{top}/RECORD.json", f"{top}/XOR3_11111/seal/MANIFEST.json",
                                         f"{top}/XOR3_11111/seal/SHA256SUMS"])     # the base's file stays
        # a second push is refused by the local file
        with self.assertRaises(SystemExit):
            RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        # a stage D file changed on disk: the barrier refuses
        self.rp.write_text(RV.dumps(dict(commit=commit, branch=self.rb, base=self.base)))
        (self.inst["XOR3_11111"] / "D" / "prediction.json").write_text("changed\n")
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertFalse(ok)
        self.assertIn("differ", why)

    def test_record_commit_only_adds(self):
        commit = RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        with tempfile.TemporaryDirectory() as w:
            g("init", "-q", "--bare", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.rb}:refs/heads/r", cwd=w)
            ok, why, added = RV.additions(w, self.base, commit)
            st = g("diff-tree", "-r", "--no-commit-id", "--name-status", self.base, commit, cwd=w).split("\n")
        self.assertTrue(ok, why)
        self.assertTrue(all(x.startswith("A\t") for x in st), st)
        self.assertEqual(sorted(added), sorted(RV.record_files(self.rec, self.inst)))
        # the failed instance's stage D files are pushed with the others, and hashed in the record
        self.stage_d_push()
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertTrue(ok, why)
        with tempfile.TemporaryDirectory() as w:
            g("init", "-q", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.xb}", cwd=w)
            names = g("ls-tree", "-r", "--name-only", "FETCH_HEAD", cwd=w).split()
        self.assertIn(f"{RV.results_dir('K01')}/NOT1_22222/D/record.json", names)
        self.assertIn(f"{RV.results_dir('K01')}/NOT1_22222/D/fit_d.json", names)

    def rewrite_record(self, change):
        """Replace the remote record branch by one commit above the base that also applies CHANGE to the tree."""
        with tempfile.TemporaryDirectory() as w:
            g("init", "-q", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.rb}", cwd=w)
            g("checkout", "-q", "FETCH_HEAD", cwd=w)
            change(Path(w))
            g("add", "-A", ".", cwd=w)
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "--amend", "-m", "x", cwd=w)
            g("push", "-q", "-f", str(self.remote), f"HEAD:refs/heads/{self.rb}", cwd=w)
            return g("rev-parse", "HEAD", cwd=w)

    def test_a_record_commit_that_deletes_or_changes_a_base_file_is_refused(self):
        for change in (lambda w: (w / "DRAW.json").unlink(), lambda w: (w / "DRAW.json").write_text("changed\n")):
            for f in (self.rp, self.log):
                f.unlink(missing_ok=True)
            g("update-ref", "-d", f"refs/heads/{self.rb}", cwd=self.remote)
            g("update-ref", "-d", f"refs/heads/{self.xb}", cwd=self.remote)
            RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
            self.stage_d_push()
            commit = self.rewrite_record(change)
            self.rp.write_text(RV.dumps(dict(commit=commit, branch=self.rb, base=self.base)))
            ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
            self.assertFalse(ok)
            self.assertIn("does not only add files", why)
            self.rp.unlink()                                   # the crash window refuses it too
            with self.assertRaises(SystemExit):
                RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)

    def test_publications_append(self):
        RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.stage_d_push()
        rec_file = self.t / "noisy_record.json"
        rec_file.write_text(json.dumps(dict(status="done")) + "\n")
        c2 = RV.push_results(self.remote, self.xb, self.base, "K01", "N0", {"XOR3_11111/N0/noisy_record.json": rec_file},
                             self.log)
        with self.assertRaises(SystemExit):
            RV.push_results(self.remote, self.xb, self.base, "K01", "N0", {}, self.log)
        top = RV.results_dir("K01")
        with tempfile.TemporaryDirectory() as w:
            g("init", "-q", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.xb}", cwd=w)
            names = g("ls-tree", "-r", "--name-only", "FETCH_HEAD", cwd=w).split()
            self.assertEqual(g("rev-parse", "FETCH_HEAD", cwd=w), c2)
            first = g("rev-list", "--reverse", "FETCH_HEAD", cwd=w).split()
            self.assertEqual(RV.results_appended(w, self.base, c2), (True, None))
            status = g("log", "--format=", "--name-status", f"{self.base}..FETCH_HEAD", cwd=w).split("\n")
        self.assertTrue(all(x.startswith("A\t") for x in status if x), status)   # every publication only adds
        self.assertIn("DRAW.json", names)                                         # the base's file stays
        self.assertIn(f"{top}/XOR3_11111/D/record.json", names)                   # the stage D files stay
        self.assertIn(f"{top}/XOR3_11111/N0/noisy_record.json", names)
        self.assertIn(f"{top}/publications/N0.json", names)
        self.assertEqual(first[0], self.base)
        # a publication that would change a published file is refused: a status is a new file per stage
        rec_file.write_text(json.dumps(dict(status="changed")) + "\n")
        with self.assertRaises(SystemExit):
            RV.push_results(self.remote, self.xb, self.base, "K01", "N1", {"XOR3_11111/N0/noisy_record.json": rec_file},
                            self.log)
        self.assertEqual(RV.remote_tip(self.remote, self.xb), c2)                 # nothing pushed

    def test_latest_status(self):
        d = self.t / "res" / "XOR3_11111"
        self.assertEqual(RV.latest_status(d), {})
        (d / "status").mkdir(parents=True)
        for k in ("N0", "D4", "N1"):
            (d / "status" / f"{k}.json").write_text(json.dumps(dict(at=k)))
        self.assertEqual(RV.latest_status(d), dict(at="N1"))

    def test_a_results_branch_that_deletes_or_changes_a_file_is_not_appended(self):
        RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.stage_d_push()
        top = RV.results_dir("K01")
        for change in (lambda w: (w / "DRAW.json").unlink(),
                       lambda w: (w / top / "XOR3_11111" / "D" / "record.json").write_text("changed\n")):
            with tempfile.TemporaryDirectory() as w:
                w = Path(w)
                g("init", "-q", cwd=w)
                g("fetch", "-q", str(self.remote), f"refs/heads/{self.xb}", cwd=w)
                g("checkout", "-q", "FETCH_HEAD", cwd=w)
                change(w)
                (w / top / "extra.json").write_text("{}\n")
                g("add", "-A", ".", cwd=w)
                g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "-m", "a later publication", cwd=w)
                tip = g("rev-parse", "HEAD", cwd=w)
                ok, why = RV.results_appended(w, self.base, tip)
            self.assertFalse(ok)
            self.assertIn("does not only add files", why)

    def test_crash_window_same_record_is_accepted(self):
        commit = RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.rp.unlink()                                            # the crash: pushed, the local file never written
        again = RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.assertEqual(again, commit)
        self.assertTrue(json.loads(self.rp.read_text())["adopted"])
        self.assertEqual(RV.remote_tip(self.remote, self.rb), commit)   # nothing pushed

    def test_crash_window_different_content_is_refused(self):
        RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.rp.unlink()
        other = json.loads(json.dumps(self.rec))
        other["instances"][0]["cause"] = "changed"
        with self.assertRaises(SystemExit):
            RV.push_record(self.remote, self.rb, self.base, other, self.inst, self.rp)
        (self.inst["XOR3_11111"] / "seal" / "MANIFEST.json").write_text("changed seal\n")
        with self.assertRaises(SystemExit):
            RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)

    def test_crash_window_two_commits_is_refused(self):
        RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.rp.unlink()
        with tempfile.TemporaryDirectory() as w:                    # someone pushed a second commit on the branch
            g("init", "-q", cwd=w)
            g("fetch", "-q", str(self.remote), f"refs/heads/{self.rb}", cwd=w)
            g("checkout", "-q", "FETCH_HEAD", cwd=w)
            g("-c", "user.email=none", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x", cwd=w)
            g("push", "-q", str(self.remote), f"HEAD:refs/heads/{self.rb}", cwd=w)
        with self.assertRaises(SystemExit):
            RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)

    def test_barrier_refuses_when_the_record_is_not_public(self):
        RV.push_record(self.remote, self.rb, self.base, self.rec, self.inst, self.rp)
        self.stage_d_push()
        self.assertTrue(RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)[0])
        g("update-ref", "-d", f"refs/heads/{self.rb}", cwd=self.remote)       # the branch is no longer public
        ok, why = RV.barrier(self.remote, self.rb, self.rp, self.rec, self.inst, self.log)
        self.assertFalse(ok)
        self.assertIn("not at the record commit", why)


if __name__ == "__main__":
    unittest.main(verbosity=1)
