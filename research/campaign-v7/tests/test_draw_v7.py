"""Campaign v7: unit tests of the beacon draw (draw_v7.py) and the exclusion list (excluded_v7.py). No simulation.
The BLS check of the real quicknet round 1 000 000 runs only when py_ecc is importable (requirements_beacon.txt).

  python -B tests/test_draw_v7.py
"""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import draw_v7 as D  # noqa: E402
import excluded_v7 as X  # noqa: E402

# drand quicknet round 1 000 000 (also held in research/layered-networks/dev/freeze/final/inputs/DRAW_REHEARSAL.json);
# its time is 2023-09-27T08:29:24Z, so a push at 08:19:24Z gives exactly this round under the 600 s rule
ROUND = {"randomness": "b22aad4794f7451896f7a371aa46106fd84d919f3f569acd5b2fddf1d1440af3", "round": 1000000,
         "signature": "83ad29e4c409f9470fc2ef02f90214df49e02b441a1a241a82d622d9f608ef98fd8b11a029f1bee9d9e83b45088abe72"}
PUSH = "2023-09-27T08:19:24Z"


def ok_verify(chain, rnd):
    return dict(ok=True)


def excluded(seeds=()):
    return D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=sorted(seeds)))


try:
    import py_ecc  # noqa: F401
    HAVE_ECC = True
except ImportError:
    HAVE_ECC = False


class Beacon(unittest.TestCase):
    def test_round_rule(self):
        self.assertEqual(D.beacon_verify.round_after(D.beacon_chain.QUICKNET, PUSH, D.ANNOUNCE_DELAY_S), 1000000)
        self.assertEqual(D.beacon_verify.round_after(D.beacon_chain.QUICKNET, "2023-09-27T08:19:24.000001Z", 600), 1000001)

    def test_wrong_round_refused(self):
        with self.assertRaises(SystemExit):
            D.checked_round(dict(ROUND, round=999999), PUSH, ok_verify)

    def test_failed_verification_refused(self):
        with self.assertRaises(SystemExit):
            D.checked_round(ROUND, PUSH, lambda c, r: dict(ok=False))

    @unittest.skipUnless(HAVE_ECC, "py_ecc not importable")
    def test_real_round_verifies(self):
        self.assertTrue(D.beacon_verify.verify(D.beacon_chain.QUICKNET, ROUND)["ok"])
        bad = dict(ROUND, randomness="0" * 64)
        self.assertFalse(D.beacon_verify.verify(D.beacon_chain.QUICKNET, bad)["ok"])


class Draw(unittest.TestCase):
    def test_deterministic_and_sized(self):
        a = D.draw("campaign", ROUND, PUSH, excluded(), n_machines=15, verify=ok_verify)
        b = D.draw("campaign", copy.deepcopy(ROUND), PUSH, excluded(), n_machines=15, verify=ok_verify)
        self.assertEqual(D.canon(a), D.canon(b))
        self.assertEqual(len(a["seeds"]), 60)
        self.assertEqual(len(set(a["seeds"])), 60)
        self.assertTrue(all(10000 <= s < 100000 for s in a["seeds"]))
        self.assertEqual(sum(len(v) for v in a["machines"].values()), 60)
        self.assertEqual(a["machines"]["K01"], a["seeds"][0::15])

    def test_exclusion_with_calibration_noise_seed(self):
        first = D.draw("campaign", ROUND, PUSH, excluded(), n_machines=1, verify=ok_verify)["seeds"][0]
        for j in range(5):                                    # 10 S + 4 (the calibration) excludes too
            got = D.draw("campaign", ROUND, PUSH, excluded([10 * first + j]), n_machines=1, verify=ok_verify)["seeds"]
            self.assertNotIn(first, got)
        got = D.draw("campaign", ROUND, PUSH, excluded([10 * first + 5]), n_machines=1, verify=ok_verify)["seeds"]
        self.assertEqual(got[0], first)

    def test_d4_audit_sample(self):
        self.assertEqual(D.d4_audit(list(range(100, 113))), [105, 111])
        r = D.draw("campaign", ROUND, PUSH, excluded(), n_machines=4, verify=ok_verify)
        self.assertEqual(r["d4_audit"], r["seeds"][5::6])
        self.assertEqual(len(r["d4_audit"]), 10)

    def test_rehearsal_from_the_freeze_commit(self):
        import draw_v6
        commit = "a" * 40
        with self.assertRaises(SystemExit):
            D.draw_from_commit("rehearsal", commit, excluded(), 1)                      # P-12 size and label unset
        saved = D.sizes_labels
        D.sizes_labels = lambda: dict(campaign=(60, "NET7"), rehearsal=(3, "NET7-R"))
        try:
            r = D.draw_from_commit("rehearsal", commit, excluded(), 1)
            first = [draw_v6.candidate(commit, "NET7-R", "XOR3", k) for k in range(3)]     # v6's rule, reused
            self.assertEqual(r["seeds"], first if len(set(first)) == 3 else r["seeds"])
            self.assertEqual((r["seed_commit"], r["label"], r["size"]), (commit, "NET7-R", 3))
            got = D.draw_from_commit("rehearsal", commit, excluded([10 * r["seeds"][0] + 4]), 1)["seeds"]
            self.assertNotIn(r["seeds"][0], got)                                            # 10 S + 4 excludes too
            with self.assertRaises(SystemExit):
                D.draw_from_commit("rehearsal", "abc", excluded(), 1)
        finally:
            D.sizes_labels = saved

    def test_placeholders_refuse(self):
        with self.assertRaises(SystemExit):
            D.draw("campaign", ROUND, PUSH, excluded(), verify=ok_verify)              # P-19 unset
        with self.assertRaises(SystemExit):
            D.draw("rehearsal", ROUND, PUSH, excluded(), n_machines=4, verify=ok_verify)  # P-12 size and label unset
        self.assertEqual(D.sizes_labels()["rehearsal"], (None, None))
        self.assertFalse(hasattr(D, "N_MACHINES"))

    def test_bad_excluded_refused(self):
        with self.assertRaises(SystemExit):
            D.draw("campaign", ROUND, PUSH, D.canon(dict(format="campaign-v6-excluded/1", seeds=[])), 4, ok_verify)
        with self.assertRaises(SystemExit):
            D.draw("campaign", ROUND, PUSH, D.canon(dict(format=D.EXCLUDED_FORMAT, seeds=[3, 2])), 4, ok_verify)

    def test_net7_formula(self):
        import hashlib
        h = int.from_bytes(hashlib.sha256(f"{ROUND['randomness']}|1000000|NET7|0".encode()).digest(), "big")
        self.assertEqual(D.candidate(ROUND["randomness"], 1000000, "NET7", 0), 10000 + h % 90000)
        self.assertEqual(D.sizes_labels()["campaign"], (60, "NET7"))


class Excluded(unittest.TestCase):
    def test_final_refuses_while_placeholders(self):
        self.assertEqual(X.PLACEHOLDERS, dict(FEASIBILITY="feasibility_P22", V7_DEV="v7_dev_seeds"))
        self.assertFalse(hasattr(X, "CRYPTO") or hasattr(X, "FEASIBILITY") or hasattr(X, "V7_DEV"))  # not in the code
        self.assertEqual(X.blocking(), dict(FEASIBILITY=None, V7_DEV=None))   # PLACEHOLDERS.json: null until filled
        for name in X.PLACEHOLDERS:
            given = {**dict(FEASIBILITY=[], V7_DEV=[]), name: None}              # one blocking source unset
            with self.assertRaises(SystemExit) as e:
                X.build(final=True, given=given)
            self.assertIn(name, str(e.exception))
        doc = X.build(final=True, given=dict(FEASIBILITY=[], V7_DEV=[12345]))  # all given (even empty): builds
        self.assertEqual(doc["sources"]["missing"], [])
        self.assertTrue({12345, 123450, 123454} <= set(doc["seeds"]))
        self.assertEqual(X.check(D.canon(doc), given=dict(FEASIBILITY=[], V7_DEV=[12345])), (True, None))

    def test_other_tracks(self):
        self.assertEqual(X.OTHER_TRACKS, (56047,))
        self.assertIn(56047, X.LAYERS_5_7)                           # already on the design-seed line
        self.assertEqual(X.build(final=False)["sources"]["other_tracks"], [56047])

    def test_test_build_covers_sources(self):
        doc = X.build(final=False)
        ex = set(doc["seeds"])
        v6 = json.loads(X.V6_LIST.read_text())["seeds"]
        self.assertTrue(set(v6) <= ex)
        for s in (56047, 84439, 91132, 36892, 34461, 42193, 76342, 60616, 12488):
            self.assertTrue(all(10 * s + j in ex for j in range(5)), s)
            self.assertIn(s, ex)
        for f in X.V6_DRAWS:
            for v in json.loads(f.read_text())["groups"].values():
                self.assertTrue(all(10 * s + 4 in ex for s in v))
        self.assertTrue({421934, 421938} <= ex)
        self.assertEqual(X.check(D.canon(doc)), (True, None))
        doc["seeds"] = doc["seeds"][1:]
        self.assertFalse(X.check(D.canon(doc))[0])

    def test_excluded_seed_never_drawn(self):
        doc = X.build(final=False)
        r = D.draw("campaign", ROUND, PUSH, D.canon(doc), n_machines=15, verify=ok_verify)
        ex = set(doc["seeds"])
        self.assertFalse(any(D.excluded_test(s, ex) for s in r["seeds"]))


if __name__ == "__main__":
    unittest.main()
