"""Tests of analysis_v5.py's two layers (no root, no simulation). Run: python3 -B tests/test_analysis_v5.py"""
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import analysis_v5 as V  # noqa: E402


class FakeRoot:
    def __init__(self, path):
        self.path = Path(path)

    def exists(self, rel):
        return (self.path / rel).is_file()

    def json(self, rel):
        return json.loads((self.path / rel).read_text()) if self.exists(rel) else None

    def file(self, rel):
        return self.path / rel

TH = dict(K0=dict(NOT1=30, ANDOR3=20, XOR3=20), K3=dict(NOT1=5, ANDOR3=5, XOR3=5))   # thresholds.json


def inst(root, name, eligible, outside=False):
    d = Path(root) / name
    (d / "seal").mkdir(parents=True)
    (d / "N0").mkdir()
    tag, seed = name.split("_")
    rg = {"c1_0": [[11200], [12800]], "c1_1": [[12800], [11200]]}
    pred = dict(tag=tag, seed=int(seed), prediction=dict(words={"1/0/0": "sF"}),
                v5=dict(eligibility=dict(eligible=eligible, why=[] if eligible else ["c1_0: minimum F margin 9 ns < 1580"]),
                        designated_noisy=eligible, arrival_ranges=dict(cells=rg),
                        announced={"c1_0": {"1/0/0": "sF"}} if eligible else None))
    (d / "seal" / f"{name}.json").write_text(json.dumps(pred))
    T = 100
    rec = dict(lessons=[dict(layer=1, cell=0, group=0, round=0, slot=0)],
               slots=[dict(kind="lesson", T=T, reads=[dict(layer=1, index=0, arrivals=[T + 11200, T + (13200 if outside else 12800)],
                                                            emission=None)])])
    (d / "N0" / "noisy_record.json").write_text(json.dumps(rec))
    (d / "status.json").write_text(json.dumps(dict(steps={"N0": dict(status="done"), "C0": dict(status="done")})))


def test_layer_v5_and_counts():
    with tempfile.TemporaryDirectory() as t:
        for n, e, o in (("XOR3_1", True, False), ("XOR3_2", True, True), ("XOR3_3", False, False)):
            inst(t, n, e, o)
        rows = [dict(machine="K01", instance=n, group="XOR3", seed=int(n[-1]), K0=dict(counted=True, refuted=False),
                     K3=dict(counted=False), stage_d=dict(room_K3=False), comparisons=dict(C0=dict(verdict="agrees")))
                for n in ("XOR3_1", "XOR3_2", "XOR3_3")]
        res = dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=TH)
        res = V.layer_v5(res, {"K01": dict(R=FakeRoot(t))})
        res = V.layer_counts_v5(res, None)
        c = res["counts"]["XOR3"]["K0"]
        assert c["held"]["list"] == ["XOR3_1"]
        assert c["premise_violated"]["list"][0]["instance"] == "XOR3_2"
        assert c["not_eligible_v5"]["list"][0]["instance"] == "XOR3_3"
        assert res["counts"]["XOR3"]["K3"]["counted"] == 0 and res["groups"]["XOR3"]["K3"]["verdict"] == "not established"
        assert res["counts"]["XOR3"]["K3"]["not_eligible_v5"]["list"][0]["instance"] == "XOR3_3"     # no room: observed
        assert res["groups"]["XOR3"]["K0"]["verdict"] == "held on one instance"
        assert res["noise_v5"]["N1"]["designated"] == 2
        assert not res.get("machines_attention")          # XOR3_2's word agrees: no top-level flag


def test_premise_violated_with_a_differing_word_is_flagged_at_the_top():
    with tempfile.TemporaryDirectory() as t:
        inst(t, "XOR3_7", True, outside=True)
        rec = json.loads((Path(t) / "XOR3_7" / "N0" / "noisy_record.json").read_text())
        rec["slots"][0]["reads"][0]["emission"] = 5           # observed F where the seal says s
        (Path(t) / "XOR3_7" / "N0" / "noisy_record.json").write_text(json.dumps(rec))
        rows = [dict(machine="K02", instance="XOR3_7", group="XOR3", seed=7, K0=dict(counted=True, refuted=True),
                     comparisons=dict(C0=dict(verdict="refuted")))]
        res = V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=TH),
                         {"K02": dict(R=FakeRoot(t))})
        assert res["instances"][0]["K0"] == dict(counted=False, premise_violated=True)
        assert any(m.startswith("PREMISE VIOLATED WITH A DIFFERING WORD: XOR3_7") for m in res["machines_attention"])
        assert res["verdict_v5"]["published"][0] == "XOR3_7"


def test_thresholds_and_driver():
    assert V.THRESHOLDS_V5 == dict(NOT1=30, ANDOR3=20, XOR3=20) and V.DRAW_SIZES_V5 == dict(NOT1=60, ANDOR3=32, XOR3=53)
    d = V.V5_DRIVER()
    assert d["driver"] == "launch_v5" and d["driver_sha256"] != d["steps_provider_sha256"]



def test_check_draw_uses_the_v5_sizes():
    seen = {}

    def fake(kw, mode, outdir, tree_commit=None, **k):
        seen[mode] = dict(V.A.DRAW_SIZES if mode == "campaign" else V.A.DRAW_SIZES_REHEARSAL)
        return "ok"
    real = V.A.check_draw
    V.A.check_draw = fake
    try:
        assert V.check_draw({}, "campaign", None) == "ok" and V.check_draw({}, "rehearsal", None) == "ok"
    finally:
        V.A.check_draw = real
    assert seen == dict(campaign=dict(NOT1=60, ANDOR3=32, XOR3=53), rehearsal=dict(NOT1=6, ANDOR3=6, XOR3=32)), seen
    assert V.A.DRAW_SIZES == dict(NOT1=60, ANDOR3=32, XOR3=37), "analysis.py's own pins are restored"


def test_rehearsal_plans_main_20_and_wave_12():
    import random
    r = random.Random(7)
    s = r.sample(range(10000, 100000), 44)
    draw = dict(groups=dict(NOT1=s[:6], ANDOR3=s[6:12], XOR3=s[12:44]))
    main, wave, _ = V.expected_plans_v5(draw, "rehearsal")
    x3 = lambda ps: sorted(x for p in ps.values() for x in (p["groups"].get("XOR3") or {}).get("seeds", []))
    assert sorted(main) == [f"K{k:02d}" for k in range(1, 13)] and sorted(wave) == [f"W{k:02d}" for k in range(1, 13)]
    assert x3(main) == sorted(s[12:32]) and x3(wave) == sorted(s[32:44])
    assert sum(len(g["seeds"]) for p in main.values() for k, g in p["groups"].items() if k != "XOR3") == 12
    e, w, _ = V.expected_plans_v5(dict(groups=dict(NOT1=s[:6], ANDOR3=s[6:12], XOR3=s[12:44])), "campaign")
    assert w == {} and len(e) == 12


def two_rehearsal_fixture(d):
    """Rehearsal 1's published files (tests/fixtures/rehearsal1) and a stand-in rehearsal 2 of 6/6/32 on the published
    quicknet round 20000000 (the round tests/test_campaign.py uses), over rehearsal 2's exact list."""
    import datetime
    import hashlib
    import beacon_chain
    import beacon_verify
    import draw_seeds as D
    fx = V.HERE / "tests" / "fixtures" / "rehearsal1"
    ex = json.loads((V.HERE / "EXCLUDED.json").read_text())
    r1b = (fx / "DRAW.json").read_bytes()
    r1 = json.loads(r1b)
    br = dict(round=20000000, randomness="f39c98df5525968e6622e0c63edb3d1f9c5607cf780db78abdded36e4b3dba95",
              signature="96892582a33552a7b67ba44ef09c3ccd535bbebe760c93ecf45be8958d0c0f06390c6d19d7bf492eb806af7eef6b125c")
    t0 = beacon_verify.round_time(beacon_chain.QUICKNET, br["round"]) - beacon_verify.DELAY_S
    push = datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    r2l = Path(d) / "R2_LIST.json"
    r2l.write_bytes(V.A.rehearsal2_list(ex, r1, r1b))
    a2 = Path(d) / "R2_ANNOUNCE.txt"
    a2.write_text(f"format layered-draw-announce/1\nmode rehearsal\nexcluded_sha256 {hashlib.sha256(r2l.read_bytes()).hexdigest()}\n"
                  "sizes NOT1=6 ANDOR3=6 XOR3=32\n")
    d2 = D.draw(br["randomness"], br["round"], json.loads(r2l.read_bytes()), dict(NOT1=6, ANDOR3=6, XOR3=32))
    f2 = Path(d) / "R2_DRAW.json"
    f2.write_bytes(D.canon(dict(d2, beacon_round=br, announce=dict(branch=V.A.ANNOUNCE_BRANCH["rehearsal"],
                                                                    commit="0" * 40, push_utc=push))))
    exact = Path(d) / "CAMPAIGN_LIST.json"
    exact.write_bytes(V.A.campaign_list(ex, d2, f2.read_bytes(), r1, r1b))
    kw = dict(rehearsal_draw=str(f2), rehearsal_excluded=str(r2l), rehearsal_announce=str(a2),
              rehearsal1_draw=str(fx / "DRAW.json"), rehearsal1_excluded=str(fx / "EXCLUDED_PUBLISHED.json"),
              rehearsal1_announce=str(fx / "DRAW_ANNOUNCE.txt"), excluded=str(exact))
    later = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return kw, dict(announce=dict(push_utc=later)), d2


R1_DRAW_COMMIT = "f74b75fbdf72a5e57abe4ef8c5694197df0335dd"     # evidence/combined-rehearsal-draw-result, DRAW.json
R1_DRAW_BRANCH = "evidence/combined-rehearsal-draw-result"


def retrieved_rehearsal1_draw():
    """Rehearsal 1's DRAW.json retrieved at its stated commit (fetched read-only by name if this clone lacks it); it
    must be the fixture's bytes, the published b8aaefd9…."""
    import subprocess
    top = V.HERE.parents[1]
    git = lambda *a: subprocess.run(["git", "-C", str(top), *a], capture_output=True)
    if git("cat-file", "-e", R1_DRAW_COMMIT + "^{commit}").returncode != 0:
        git("fetch", "-q", "--depth", "1", "origin", f"refs/heads/{R1_DRAW_BRANCH}")
    got = git("show", f"{R1_DRAW_COMMIT}:DRAW.json")
    assert got.returncode == 0, f"rehearsal 1's DRAW.json not retrievable at {R1_DRAW_COMMIT[:12]}: {got.stderr[-200:]!r}"
    assert got.stdout == (V.HERE / "tests" / "fixtures" / "rehearsal1" / "DRAW.json").read_bytes(), "fixture differs"
    assert V.sha(V.HERE / "tests" / "fixtures" / "rehearsal1" / "DRAW.json").startswith("b8aaefd9")
    return got.stdout


EXPECTED_SOURCE_COMMITS = dict(scan="e38b4df39ee3dac881951e0dee5bd8b3362c70db", rehearsal1=R1_DRAW_COMMIT,
                               xor_step1="e12463c4140d568159648e76a81eccf59d5f3530",
                               xor_step2="e12463c4140d568159648e76a81eccf59d5f3530",
                               xor_step3="e12463c4140d568159648e76a81eccf59d5f3530")


def source_commit_problems(reg):
    """The freeze's register must name, for each part, the expected full commit it was read at, and carry each one in
    its refs (the refs are commit shas; a branch name proves nothing)."""
    sc = reg["register"].get("source_commits")
    out = [] if sc == EXPECTED_SOURCE_COMMITS else [f"source_commits {sc}"]
    return out + [f"{c} ({k}) not in refs" for k, c in EXPECTED_SOURCE_COMMITS.items() if c not in set(reg["refs"])]


def scan_stand_in(d, register):
    """A stand-in for the old procedure's second scan, in draw_seeds.scan's exact shape (its format, rule, refs with
    HEAD and main at one tip, seeds, count, seeds_sha256, canonical bytes), holding the register's seeds. The register
    itself is not a scan: its refs are tip shas only."""
    import draw_seeds
    import hashlib
    r = json.loads(Path(register).read_text())
    tip = "0" * 40
    s = dict(format=r["format"], rule=r["rule"], refs={"HEAD": dict(tip=tip, numbers=0),
                                                      "refs/remotes/origin/main": dict(tip=tip, same_tree_as_scanned=True)},
             seeds=r["seeds"], count=len(r["seeds"]),
             seeds_sha256=hashlib.sha256(draw_seeds.canon(r["seeds"])).hexdigest())
    f = Path(d) / "SCAN_STAND_IN.json"
    f.write_bytes(draw_seeds.canon(s))
    return f


def test_campaign_rereads_both_rehearsals_r2_at_6_6_32():
    """The campaign path re-reads rehearsal 1 at its historical 6/6/6 and rehearsal 2 at 6/6/32, with the exclusion by
    the register and no second scan; analysis.py's own verifier refuses that rehearsal 2."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        kw, info, d2 = two_rehearsal_fixture(d)
        assert {g: len(v) for g, v in d2["groups"].items()} == dict(NOT1=6, ANDOR3=6, XOR3=32)
        stand_in = scan_stand_in(Path(d), V.HERE / "EXCLUDED.json")
        try:
            V.A.check_rehearsal_seeds(dict(kw, second_scan=str(stand_in)),
                                      dict(announce=dict(info["announce"], second_scan_sha256=V.sha(stand_in))),
                                      Path(d), None, False, "campaign")
            raise AssertionError("analysis.py's verifier was expected to refuse a 6/6/32 rehearsal 2")
        except SystemExit as e:
            assert "sizes" in str(e), e
        out = V.check_rehearsal_seeds(dict(kw), info, Path(d), None, False, "campaign")
        assert out["rehearsal2"]["sizes_checked"] == dict(NOT1=6, ANDOR3=6, XOR3=32)
        assert out["rehearsal1"]["sizes_checked"] == dict(NOT1=6, ANDOR3=6, XOR3=6)
        assert out["rehearsal1"]["seeds"] == 18 and out["rehearsal2"]["seeds"] == 44
        assert out["rehearsal1"]["signature_verified"] and out["rehearsal2"]["signature_verified"]
        assert V.A.DRAW_SIZES_REHEARSAL == dict(NOT1=6, ANDOR3=6, XOR3=6), "analysis.py's pin is restored"
        # the source at its stated commit: every rehearsal-1 seed and noise seed is taken over into the accepted list
        r1b = retrieved_rehearsal1_draw()
        r1s = sorted(s for g in json.loads(r1b)["groups"].values() for s in g)
        want = set(r1s) | {10 * s + n for s in r1s for n in range(4)}
        accepted = set(json.loads(Path(kw["excluded"]).read_text())["seeds"])
        assert len(r1s) == 18 and want <= accepted, sorted(want - accepted)[:5]
        reg = json.loads((V.HERE / "EXCLUDED.json").read_text())
        if "register" in reg:                                # the freeze's register names its sources by commit
            part = reg["register"]["parts"]["rehearsal1"]
            assert part["sha256"] == __import__("hashlib").sha256(r1b).hexdigest()
            assert want <= set(reg["seeds"]), sorted(want - set(reg["seeds"]))[:5]
            assert source_commit_problems(reg) == [], source_commit_problems(reg)
            cut = dict(reg, refs=[x for x in reg["refs"] if x != R1_DRAW_COMMIT])      # negative: one source commit gone
            assert any(R1_DRAW_COMMIT in x for x in source_commit_problems(cut)), "a missing source commit must be seen"
        # the negative case: the same list without one rehearsal-1 seed is refused, naming it
        import draw_seeds as D_
        import hashlib as H_
        lst = json.loads(Path(kw["excluded"]).read_text())
        miss = dict(lst, seeds=[s for s in lst["seeds"] if s != r1s[0]])
        miss.update(count=len(miss["seeds"]), seeds_sha256=H_.sha256(D_.canon(miss["seeds"])).hexdigest())
        mf = Path(d) / "LIST_WITHOUT_ONE.json"
        mf.write_bytes(D_.canon(miss))
        try:
            V.check_rehearsal_seeds(dict(kw, excluded=str(mf)), info, Path(d), None, False, "campaign")
            raise AssertionError("a list lacking a rehearsal-1 seed must be refused")
        except SystemExit as e:
            assert str(r1s[0]) in str(e), e
        # the scan is a cross-check only: an extra seed in it is reported, not refused, not added
        sc = Path(d) / "SCAN.json"
        listed = set(json.loads(Path(kw["excluded"]).read_text())["seeds"])
        new = next(x for x in range(10000, 100000) if x not in listed)
        sc.write_text(json.dumps(dict(seeds=[new])))
        out = V.check_rehearsal_seeds(dict(kw, second_scan=str(sc)), info, Path(d), None, False, "campaign")
        assert out["second_scan_cross_check"]["seeds_not_in_list"] == [new]
        assert new not in set(json.loads(Path(kw["excluded"]).read_text())["seeds"]), "never added"
        # a rehearsal 2 seed (one of the 12 wave seeds) missing from the campaign's list: refused, naming it
        lst = json.loads(Path(kw["excluded"]).read_text())
        w12 = d2["groups"]["XOR3"][-1]
        lst["seeds"] = [x for x in lst["seeds"] if x != w12]
        bad = Path(d) / "BAD_LIST.json"
        bad.write_text(json.dumps(lst))
        try:
            V.check_rehearsal_seeds(dict(kw, excluded=str(bad)), info, Path(d), None, False, "campaign")
            raise AssertionError("must refuse")
        except SystemExit as e:
            assert f"lacks rehearsal2 seeds [{w12}]" in str(e), e


class DirRoot:
    """A root reduced to what regenerate_v5 reads (the manifests are analysis.py's own business, tested there)."""
    def __init__(self, path):
        self.path = Path(path)

    def exists(self, rel):
        return (self.path / rel).is_file()

    def file(self, rel):
        return self.path / rel

    def bytes(self, rel):
        return (self.path / rel).read_bytes() if self.exists(rel) else None


def test_regenerate_v5_recomputes_the_v5_seal():
    """B1: the v5 seal is regenerated (stage_d6 predict, injected here because it needs the Lean kernel, then the real
    stage_d7 augment) and compared byte for byte; the four ways of differing are each a defect with its reason."""
    import shutil
    import tempfile
    src = V.HERE / "dev" / "dryrun_c" / "XOR3_9806"
    with tempfile.TemporaryDirectory() as d:
        inst = Path(d) / "XOR3_9806"
        for f in ("D/record.json", "D/overlay_d.json", "inv/inverter_gate.json"):
            (inst / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src / f, inst / f)
        import stage_d
        p = json.loads((src / "D" / "prediction.json").read_text())
        p["code"]["stage_d6.py"], p["kernel"] = "0" * 64, dict(stand_in=True)     # the two analyze10 fields
        p["code"]["config.json"] = stage_d.sha256_file(V.HERE / "config.json")
        (inst / "D" / "prediction.json").write_bytes(stage_d.canon(p))
        import stage_d7
        stage_d7.augment(V.HERE / "specs" / "xor3.json", inst / "D", inst / "V5",
                         inverters=inst / "inv" / "inverter_gate.json")
        (inst / "seal").mkdir()
        shutil.copyfile(inst / "V5" / "prediction.json", inst / "seal" / "XOR3_9806.json")
        plan = dict(groups=dict(XOR3=dict(spec="specs/xor3.json")))
        status = dict(group="XOR3")
        real = V.regen_d6
        V.regen_d6 = lambda args, t, env: shutil.copyfile(inst / "D" / "prediction.json", t / "prediction.json") and None
        try:
            R = DirRoot(d)
            run = lambda: V.regenerate_v5(R, "XOR3_9806", plan, status, "unused", "XOR3_9806/seal/XOR3_9806.json")
            assert run() == (True, None), run()
            sealed = (inst / "seal" / "XOR3_9806.json").read_bytes()
            v = json.loads(sealed)
            # (a) one field of the v5 part changed in the seal: the regeneration differs
            v2 = json.loads(sealed)
            v2["v5"]["designated_noisy"] = not v2["v5"]["designated_noisy"]
            (inst / "seal" / "XOR3_9806.json").write_bytes(stage_d.canon(v2))
            ok, why = run()
            assert not ok and "regenerated v5 prediction differs from the seal" in why and "designated_noisy" in why, why
            # (b) V5/prediction.json not the seal
            (inst / "seal" / "XOR3_9806.json").write_bytes(sealed)
            (inst / "V5" / "prediction.json").write_bytes(sealed + b" ")
            assert run() == (False, "V5/prediction.json differs from its seal")
            (inst / "V5" / "prediction.json").write_bytes(sealed)
            # (c) the seal minus v5 is not D/prediction.json
            (inst / "D" / "prediction.json").write_bytes(stage_d.canon(dict(p, seed=1)))
            assert run() == (False, "the seal without its v5 fields is not D/prediction.json")
            (inst / "D" / "prediction.json").write_bytes(stage_d.canon(p))
            # (d) a seal with no v5 field (a campaign.py seal)
            (inst / "seal" / "XOR3_9806.json").write_bytes(stage_d.canon(p))
            ok, why = run()
            assert not ok and "no v5 field" in why
            assert v["v5"]["eligibility"] is not None
        finally:
            V.regen_d6 = real


def test_v5_campaign_announce():
    """Listed change 8: the /3 announce. Accepted when its list is the register plus both rehearsals; refused for a
    wrong register sha256, a missing seed, an ADDED seed with the list's sha256 recomputed in the announce, and a
    cited second scan whose sha256 does not match; /2 is refused on the v5 path."""
    import hashlib
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        kw, info, d2 = two_rehearsal_fixture(d)
        r1b = Path(kw["rehearsal1_draw"]).read_bytes()
        r1, rb2 = json.loads(r1b), Path(kw["rehearsal_draw"]).read_bytes()
        reg = (V.HERE / "EXCLUDED.json").read_bytes()
        good = V.A.campaign_list(json.loads(reg), d2, rb2, r1, r1b)
        h = lambda b: hashlib.sha256(b).hexdigest()

        def announce(lst, register=reg, scan=None, scan_named=None):
            txt = (f"format layered-draw-announce/3\nmode campaign\nexcluded_sha256 {h(lst)}\nregister_sha256 {h(register)}\n"
                   "sizes NOT1=60 ANDOR3=32 XOR3=53\n" + (f"second_scan_sha256 {scan_named}\n" if scan_named else ""))
            at = {V.A.ANNOUNCE_LIST_FILE: lst, V.ANNOUNCE_REGISTER_FILE: register}
            if scan is not None:
                at[V.A.ANNOUNCE_SCAN_FILE] = scan
            return V.parse_announce_v5(txt.encode()), at

        def verdict(lst, **k):
            try:
                An, at = announce(lst, **k)
                V.check_announce_files_v5(at, An, {}, "campaign")
                return V.check_campaign_announce_v5(at, An, d2, rb2, r1, rb1=r1b)
            except SystemExit as e:
                return str(e)
        ok = verdict(good)
        assert isinstance(ok, dict) and ok["rebuilt_equal"], ok
        assert "not the freeze's EXCLUDED.json" in verdict(good, register=reg + b" ")       # a wrong register
        lst = json.loads(good)
        w12 = d2["groups"]["XOR3"][-1]
        miss = dict(lst, seeds=[x for x in lst["seeds"] if x != w12])
        assert "missing" in verdict(json.dumps(miss).encode())                          # a missing seed
        new = next(x for x in range(10000, 100000) if x not in set(lst["seeds"]))
        import draw_seeds
        added = draw_seeds.canon(dict(lst, seeds=sorted(lst["seeds"] + [new])))
        r = verdict(added)                                                               # sha recomputed in the announce
        assert isinstance(r, str) and "1 added" in r and str(new) in r, r
        scan = b'{"seeds": []}\n'
        assert isinstance(verdict(good, scan=scan, scan_named=h(scan)), dict)             # a cited scan that matches
        r = verdict(good, scan=scan, scan_named=h(b"other"))                             # a cited scan that does not
        assert isinstance(r, str) and "EXCLUDED_SECOND_SCAN.json has sha256" in r, r
        try:
            V.parse_announce_v5(b"format layered-draw-announce/2\nmode campaign\nexcluded_sha256 " + b"0" * 64 +
                                b"\nsizes NOT1=60 ANDOR3=32 XOR3=53\nsecond_scan_sha256 " + b"0" * 64 + b"\n")
            raise AssertionError("/2 must be refused on the v5 path")
        except SystemExit as e:
            assert "campaign mode reads layered-draw-announce/3 only" in str(e)
        try:                                                     # /1 in campaign mode: a plain refusal, no recursion
            V.parse_announce_v5(b"format layered-draw-announce/1\nmode campaign\nexcluded_sha256 " + b"0" * 64 +
                                b"\nsizes NOT1=60 ANDOR3=32 XOR3=53\n")
            raise AssertionError("/1 must be refused in campaign mode")
        except SystemExit as e:
            assert "campaign mode reads layered-draw-announce/3 only" in str(e)
        assert V.A.parse_announce is not V.parse_announce_v5, "analysis.py's own parser is untouched"


def test_v5_campaign_announce_online_path():
    """B2: analysis.py's check_draw, CAMPAIGN mode, NOT offline, through the v5 wrapper; only the GitHub reads are
    stubbed (announce_on_github: the commit's files, as GitHub would give them; freeze_time), the beacon round is the
    published quicknet round 20000000 and its signature is verified. /3 without a scan: accepted; with a cited scan:
    accepted; without the register file at the commit: refused. analysis.py's pins are restored after each call."""
    import datetime
    import hashlib
    import tempfile
    import beacon_chain
    import beacon_verify
    import draw_seeds as D
    with tempfile.TemporaryDirectory() as d:
        kw2, info, d2 = two_rehearsal_fixture(d)
        r1b = Path(kw2["rehearsal1_draw"]).read_bytes()
        lst = V.A.campaign_list(json.loads((V.HERE / "EXCLUDED.json").read_bytes()), d2,
                                Path(kw2["rehearsal_draw"]).read_bytes(), json.loads(r1b), r1b)
        reg = (V.HERE / "EXCLUDED.json").read_bytes()
        lf = Path(d) / "LIST.json"
        lf.write_bytes(lst)
        br = dict(round=20000000, randomness="f39c98df5525968e6622e0c63edb3d1f9c5607cf780db78abdded36e4b3dba95",
                  signature="96892582a33552a7b67ba44ef09c3ccd535bbebe760c93ecf45be8958d0c0f06390c6d19d7bf492eb806af7eef6b125c")
        t0 = beacon_verify.round_time(beacon_chain.QUICKNET, br["round"]) - beacon_verify.DELAY_S
        push = datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        an = dict(branch=V.A.ANNOUNCE_BRANCH["campaign"], commit="a" * 40, push_utc=push)
        dr = D.draw(br["randomness"], br["round"], json.loads(lst), dict(V.DRAW_SIZES_V5))
        df = Path(d) / "DRAW.json"
        df.write_bytes(D.canon(dict(dr, beacon_round=br, announce=an)))
        h = lambda b: hashlib.sha256(b).hexdigest()
        scan = b'{"seeds": [1]}\n'
        real = V.A.announce_on_github, V.A.freeze_time

        def run(with_register=True, scan_cited=False):
            text = (f"format layered-draw-announce/3\nmode campaign\nexcluded_sha256 {h(lst)}\nregister_sha256 {h(reg)}\n"
                    "sizes NOT1=60 ANDOR3=32 XOR3=53\n" + (f"second_scan_sha256 {h(scan)}\n" if scan_cited else "")).encode()

            def github(branch, outdir, files=None):
                assert V.ANNOUNCE_REGISTER_FILE in files, f"the register is not among the files read: {files}"
                at = {V.A.ANNOUNCE_LIST_FILE: lst, V.ANNOUNCE_REGISTER_FILE: reg if with_register else None,
                      V.A.ANNOUNCE_SCAN_FILE: scan if scan_cited else None}
                return an["commit"], text, push, {f: at.get(f) for f in files}
            V.A.announce_on_github = github
            V.A.freeze_time = lambda commit, outdir: "2000-01-01T00:00:00Z"
            try:
                return V.check_draw(dict(draw=str(df), excluded=str(lf)), "campaign", Path(d), "f" * 40)
            except SystemExit as e:
                return str(e)
            finally:
                V.A.announce_on_github, V.A.freeze_time = real
        r = run()
        assert isinstance(r, tuple) and r[1]["recomputed"] and r[1]["signature_verified"], r
        assert r[1]["sizes"] == V.DRAW_SIZES_V5
        r = run(scan_cited=True)
        assert isinstance(r, tuple), r
        r = run(with_register=False)
        assert isinstance(r, str) and "has no EXCLUDED_REGISTER.json" in r, r
        assert V.A.ANNOUNCE_PUBLISHED == (V.A.ANNOUNCE_LIST_FILE, V.A.ANNOUNCE_SCAN_FILE)
        assert V.A.parse_announce is not V.parse_announce_v5 and V.A.DRAW_SIZES["XOR3"] == 37


def test_v5_campaign_announce_read_at_the_commit():
    """The targeted test of the online reader. A /3 announce through analysis_v5.check_draw, CAMPAIGN mode, NOT offline, with GitHub
    simulated at the commit level only: the announce branch is a real git branch in a local repository (the frozen
    template's remote is pointed at it), and only GitHub's activity API (the push time) and the freeze's push time are
    stubbed. analysis.py's own announce_on_github fetches the branch and reads DRAW_ANNOUNCE.txt and every published
    file itself at the announce commit. (a) register only: accepted; (b) register and a cited scan: accepted. On the same
    path: a list with an added seed and its sha256 recomputed in the announce is refused when the files the reader
    fetched are rebuilt (check_campaign_announce_v5, as check_rehearsal_seeds calls it); a cited scan whose sha256 does
    not match the file at the commit is refused."""
    import datetime
    import hashlib
    import os
    import subprocess
    import tempfile
    import beacon_chain
    import beacon_verify
    import draw_seeds as D
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        kw2, info, d2 = two_rehearsal_fixture(d)
        r1b = Path(kw2["rehearsal1_draw"]).read_bytes()
        rb2 = Path(kw2["rehearsal_draw"]).read_bytes()
        reg = (V.HERE / "EXCLUDED.json").read_bytes()
        good = V.A.campaign_list(json.loads(reg), d2, rb2, json.loads(r1b), r1b)
        lj = json.loads(good)
        new = next(x for x in range(10000, 100000) if x not in set(lj["seeds"]))
        sd = sorted(lj["seeds"] + [new])                 # a self-consistent list (count, seeds_sha256), one seed added
        added = D.canon(dict(lj, seeds=sd, count=len(sd), seeds_sha256=hashlib.sha256(D.canon(sd)).hexdigest()))
        h = lambda b: hashlib.sha256(b).hexdigest()
        br = dict(round=20000000, randomness="f39c98df5525968e6622e0c63edb3d1f9c5607cf780db78abdded36e4b3dba95",
                  signature="96892582a33552a7b67ba44ef09c3ccd535bbebe760c93ecf45be8958d0c0f06390c6d19d7bf492eb806af7eef6b125c")
        t0 = beacon_verify.round_time(beacon_chain.QUICKNET, br["round"]) - beacon_verify.DELAY_S
        push = datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        branch = V.A.ANNOUNCE_BRANCH["campaign"]
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t.invalid", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t.invalid")
        real = V.A.activity_items, V.A.freeze_time, V.A.CP.FROZEN_TEMPLATE

        def run(label, lst, scan=None, scan_named=None):
            remote = d / f"remote_{label}.git"
            subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
            wt = d / f"wt_{label}"
            subprocess.run(["git", "init", "-q", "-b", branch, str(wt)], check=True)
            (wt / V.A.ANNOUNCE_LIST_FILE).write_bytes(lst)
            (wt / V.ANNOUNCE_REGISTER_FILE).write_bytes(reg)
            if scan is not None:
                (wt / V.A.ANNOUNCE_SCAN_FILE).write_bytes(scan)
            (wt / V.A.ANNOUNCE_FILE).write_bytes(
                (f"format layered-draw-announce/3\nmode campaign\nexcluded_sha256 {h(lst)}\nregister_sha256 {h(reg)}\n"
                 "sizes NOT1=60 ANDOR3=32 XOR3=53\n" + (f"second_scan_sha256 {scan_named}\n" if scan_named else "")).encode())
            subprocess.run(["git", "-C", str(wt), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(wt), "commit", "-q", "-m", "announce"], check=True, env=env)
            subprocess.run(["git", "-C", str(wt), "push", "-q", str(remote), f"{branch}:refs/heads/{branch}"], check=True,
                           capture_output=True)
            commit = subprocess.run(["git", "-C", str(wt), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            an = dict(branch=branch, commit=commit, push_utc=push)
            lf = d / f"LIST_{label}.json"
            lf.write_bytes(lst)
            dr = D.draw(br["randomness"], br["round"], json.loads(lst), dict(V.DRAW_SIZES_V5))
            df = d / f"DRAW_{label}.json"
            df.write_bytes(D.canon(dict(dr, beacon_round=br, announce=an)))
            t = json.loads(V.A.CP.FROZEN_TEMPLATE.read_text())
            t["seal_push"]["remote"] = str(remote)
            tf = d / f"TEMPLATE_{label}.json"
            tf.write_text(json.dumps(t))
            V.A.CP.FROZEN_TEMPLATE = tf
            V.A.activity_items = lambda remote_, br_, outdir: [dict(activity_type="branch_creation", after=commit,
                                                                     timestamp=push)]
            V.A.freeze_time = lambda c, outdir: "2000-01-01T00:00:00Z"
            V._ANNOUNCE_V5.clear()
            try:
                out = V.check_draw(dict(draw=str(df), excluded=str(lf)), "campaign", d, "f" * 40)
                at = dict(V._ANNOUNCE_V5["at"])
                return out, at, V.check_campaign_announce_v5(at, V._ANNOUNCE_V5["announce"], d2, rb2, json.loads(r1b), r1b)
            except SystemExit as e:
                return str(e)
            finally:
                V.A.activity_items, V.A.freeze_time, V.A.CP.FROZEN_TEMPLATE = real
        r = run("a", good)                                                      # (a) register only
        assert isinstance(r, tuple) and r[0][1]["recomputed"] and r[0][1]["signature_verified"], r
        assert set(k for k, v in r[1].items() if v is not None) == {V.A.ANNOUNCE_LIST_FILE, V.ANNOUNCE_REGISTER_FILE}
        assert r[2]["rebuilt_equal"]
        scan = b'{"seeds": [1]}\n'
        r = run("b", good, scan=scan, scan_named=h(scan))                       # (b) register and a cited scan
        assert isinstance(r, tuple) and r[1][V.A.ANNOUNCE_SCAN_FILE] == scan and r[2]["rebuilt_equal"], r
        r = run("added", added)                                                 # an added seed, its sha256 recomputed
        assert isinstance(r, str) and "1 added" in r and str(new) in r, r
        r = run("badscan", good, scan=scan, scan_named=h(b"another scan"))     # a cited scan with the wrong sha256
        assert isinstance(r, str) and "EXCLUDED_SECOND_SCAN.json has sha256" in r, r
        assert V.A.CP.FROZEN_TEMPLATE == real[2] and V.A.ANNOUNCE_PUBLISHED == (V.A.ANNOUNCE_LIST_FILE, V.A.ANNOUNCE_SCAN_FILE)



def seal_row(n, machine, identical, refuted=True, why_log="2 lines for this instance in the seal log, not exactly one",
             state=None):
    k0 = dict(counted=True, refuted=True, seal_defect=True) if refuted else dict(counted=False, not_sealed=True)
    return dict(machine=machine, instance=n, group="XOR3", seed=int(n.split("_")[1]), K0=k0,
                comparisons=dict(C0=dict(verdict="refuted" if refuted else "agrees")),
                seal=dict(regenerated_identical=identical, log_ok=False if identical else True,
                          regeneration_state="identical" if identical else (state or "failed"),
                          regeneration_why=None if identical else "regeneration failed: test",
                          log=dict(why=why_log) if identical else dict(why="ok")))


def run_v5(t, rows, machine):
    res = V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=TH), {machine: dict(R=FakeRoot(t))})
    return V.layer_counts_v5(res, None)


def test_seal_defect_a_ineligible_identical_regeneration_log_defect():
    """(a) Ineligible by the clause, N0 differing, the v5 seal regenerated identical, the seal log defective:
    not_eligible_v5, not counted, the defect at the top, the group NOT refuted (counts and groups)."""
    with tempfile.TemporaryDirectory() as t:
        inst(t, "XOR3_61", False)
        V._REGEN_V5.clear()
        res = run_v5(t, [seal_row("XOR3_61", "K06", True)], "K06")
        assert res["instances"][0]["K0"] == dict(counted=False, not_eligible_v5=True)
        att = res["machines_attention"]
        assert any(m.startswith("SEAL-LOG DEFECT: XOR3_61 on K06: the v5 seal regenerated identical; the defect is in "
                                "the seal log (2 lines") and m.endswith("not eligible in v5, not counted") for m in att), att
        assert not any("could not be regenerated" in m for m in att)
        g, c = res["groups"]["XOR3"]["K0"], res["counts"]["XOR3"]["K0"]
        assert g["refuted_instances"] == [] and g["counted"] == 0 and "refuted" not in g["verdict"], g
        assert c["refuted"]["n"] == 0 and c["not_eligible_v5"]["n"] == 1


def test_seal_defect_b_eligible_identical_regeneration_log_defect():
    """(b) Eligible, N0 differing, the v5 seal regenerated identical, the seal log defective: refuted (seal_defect),
    counted, the defect at the top, the group refuted (counts and groups)."""
    with tempfile.TemporaryDirectory() as t:
        inst(t, "XOR3_62", True)
        V._REGEN_V5.clear()
        res = run_v5(t, [seal_row("XOR3_62", "K06", True)], "K06")
        assert res["instances"][0]["K0"] == dict(counted=True, refuted=True, seal_defect=True)
        assert any(m.startswith("SEAL-LOG DEFECT: XOR3_62") and m.endswith("the refutation stands, counted")
                   for m in res["machines_attention"])
        g, c = res["groups"]["XOR3"]["K0"], res["counts"]["XOR3"]["K0"]
        assert g["refuted_instances"] == ["XOR3_62"] and "refuted" in g["verdict"] and c["refuted"]["n"] == 1, g


def test_seal_defect_c_failed_or_different_regeneration_keeps_the_refutation():
    """(c) N0 differing, the regeneration failed, then the regeneration differing with either eligibility: the
    refutation stands, counted, flagged at the top; neither the sealed fields (ineligible, or an arrival out of range)
    nor the regenerated fields (eligible or not) reclassify it; the regenerated fields are published for information."""
    with tempfile.TemporaryDirectory() as t:
        inst(t, "XOR3_63", False)                             # the seal says ineligible
        inst(t, "XOR3_64", True, outside=True)                # the seal's ranges put an arrival outside
        inst(t, "XOR3_65", True)
        inst(t, "XOR3_66", False)
        V._REGEN_V5.clear()
        for n, el in (("XOR3_65", False), ("XOR3_66", True)):  # regenerations that differ, both ways
            g = json.loads((Path(t) / n / "seal" / f"{n}.json").read_text())
            g["v5"]["eligibility"] = dict(eligible=el, why=[] if el else ["regenerated: not eligible"])
            V._REGEN_V5[(str(Path(t)), n)] = g
        res = run_v5(t, [seal_row(n, "K07", False, state="different" if n in ("XOR3_65", "XOR3_66") else "failed")
                         for n in ("XOR3_63", "XOR3_64", "XOR3_65", "XOR3_66")], "K07")
        for r in res["instances"]:
            assert r["K0"] == dict(counted=True, refuted=True, seal_defect=True), (r["instance"], r["K0"])
        att = res["machines_attention"]
        assert sum("could not be regenerated" in m for m in att) == 2 and sum("regenerates differently" in m for m in att) == 2
        info = {r["instance"]: r["v5"]["regenerated_for_information"] for r in res["instances"]}
        assert info["XOR3_63"] is None and info["XOR3_65"]["eligible"] is False and info["XOR3_66"]["eligible"] is True
        assert res["groups"]["XOR3"]["K0"]["refuted_instances"] == ["XOR3_63", "XOR3_64", "XOR3_65", "XOR3_66"]
        assert res["counts"]["XOR3"]["K0"]["refuted"]["n"] == 4
        V._REGEN_V5.clear()


def test_seal_defect_rows_agree_with_counts_and_groups():
    """Every seal-defect case at once: each instance's row agrees with its place in counts and in groups, and the v5
    verdict excludes exactly the rows that are not counted."""
    with tempfile.TemporaryDirectory() as t:
        specs = [("XOR3_71", False, False, True, True), ("XOR3_72", True, False, True, True),
                 ("XOR3_73", True, True, True, True), ("XOR3_74", False, False, False, True),
                 ("XOR3_75", True, False, False, True), ("XOR3_76", True, False, True, False),
                 ("XOR3_77", True, False, False, False)]
        V._REGEN_V5.clear()
        rows = []
        for n, el, out, identical, refuted in specs:
            inst(t, n, el, outside=out)
            rows.append(seal_row(n, "K08", identical, refuted=refuted))
        res = run_v5(t, rows, "K08")
        c, g = res["counts"]["XOR3"]["K0"], res["groups"]["XOR3"]["K0"]
        names = lambda k: sorted(x if isinstance(x, str) else x["instance"] for x in c[k]["list"])
        for r in res["instances"]:
            k0, n = r["K0"], r["instance"]
            if k0.get("counted") and k0.get("refuted"):
                assert n in names("refuted") and n in g["refuted_instances"], (n, k0)
            elif k0.get("not_eligible_v5"):
                assert n in names("not_eligible_v5") and n not in g["refuted_instances"], (n, k0)
            elif k0.get("premise_violated"):
                assert n in names("premise_violated") and n not in g["refuted_instances"], (n, k0)
            elif k0.get("not_sealed"):
                assert n in names("not_sealed") and n in g["not_sealed"], (n, k0)
            else:
                raise AssertionError((n, k0))
        assert g["counted"] == c["counted"] == sum(1 for r in res["instances"] if r["K0"].get("counted"))
        assert sorted(x["id"] for x in res["verdict_v5"]["excluded"]) == sorted(
            r["instance"] for r in res["instances"] if not r["K0"].get("counted") and not r["K0"].get("not_sealed"))
        att = res["machines_attention"]                   # every seal defect at the top, with its cause
        for r in res["instances"]:
            assert any(f": {r['instance']} on K08: " in m for m in att), (r["instance"], att)
        assert any(m.startswith("SEAL DEFECT: XOR3_77 on K08: the v5 seal could not be regenerated")
                   and m.endswith("an agreement under a defective seal counts for nothing") for m in att), att


def test_seal_defect_matrix():
    """Every single-instance case: sealed eligibility (2) x N0 arrivals in or out of range (2) x the K0 shapes the
    chain produces under a seal defect (an agreement -> not_sealed; a refutation -> seal_defect; a stop by its own check
    -> seal_defect; an N0 not completed -> unchanged) (4) x the regeneration state (identical, different, failed) (3),
    plus the same 16 with no defect: 64 cases. Each must follow the decided rule, pass the analysis's own invariants (it
    refuses otherwise), and agree with counts, groups, the v5 verdict and the noise report."""
    shapes = {
        "agree": (dict(counted=False, not_sealed=True), dict(verdict="agrees"), dict(counted=True, refuted=False)),
        "refuted": (dict(counted=True, refuted=True, seal_defect=True), dict(verdict="refuted"),
                    dict(counted=True, refuted=True)),
        "stopped": (dict(counted=True, refuted=True, stopped_by_own_check=True, seal_defect=True),
                    dict(run_kind="noiseless", verdict=None, stopped_by_own_check=True, why="failed: test"),
                    dict(counted=True, refuted=True, stopped_by_own_check=True)),
        "not_completed": (dict(counted=False), None, dict(counted=False)),
    }
    n_cases = 0
    for el in (True, False):
        for out in (False, True):
            for shape, (k0_def, c0, k0_clean) in shapes.items():
                for state in ("identical", "different", "failed", None):
                    with tempfile.TemporaryDirectory() as t:
                        V._REGEN_V5.clear()
                        inst(t, "XOR3_1", el, outside=out)
                        if state is None:
                            seal, k0 = dict(regenerated_identical=True, log_ok=True), dict(k0_clean)
                        else:
                            seal = dict(regenerated_identical=state == "identical", regeneration_state=state,
                                        regeneration_why=None if state == "identical" else "test",
                                        log_ok=state != "identical", log=dict(why="test log defect"))
                            k0 = dict(k0_def)
                            if state == "different":
                                g = json.loads((Path(t) / "XOR3_1" / "seal" / "XOR3_1.json").read_text())
                                g["v5"]["eligibility"] = dict(eligible=not el, why=[])
                                V._REGEN_V5[(str(Path(t)), "XOR3_1")] = g
                        row = dict(machine="K01", instance="XOR3_1", group="XOR3", seed=1, K0=k0, K3=dict(counted=False),
                                   comparisons=dict(C0=c0), seal=seal)
                        res = V.layer_v5(dict(instances=[row], groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=TH),
                                         {"K01": dict(R=FakeRoot(t))})
                        att = list(res.get("machines_attention") or [])
                        res = V.layer_counts_v5(res, None)       # the invariants run inside; a breach refuses
                        r = res["instances"][0]
                        label = (el, out, shape, state)
                        if state in (None, "identical"):
                            want = (dict(counted=False, not_eligible_v5=True) if not el else
                                    dict(counted=False, premise_violated=True,
                                         **({"stopped_by_own_check": True} if shape == "stopped" else {})) if out else k0)
                            assert r["K0"] == want, (label, r["K0"])
                            assert r["v5"]["status"] == ("ineligible" if not el else "premise_violated" if out else "eligible")
                        else:
                            assert r["K0"] == k0, (label, r["K0"])               # nothing reclassified, nothing created
                            assert r["v5"]["status"] == "not established" and r["v5"]["eligible"] is None, label
                            assert res["noise_v5"]["N1"]["designated"] == 0, label
                        if state is not None:
                            assert any(": XOR3_1 on K01: " in m for m in att), (label, att)
                        if state in ("different", "failed"):
                            assert not any("could not be regenerated (None)" in m for m in att), label
                        refuted = bool(r["K0"].get("counted") and r["K0"].get("refuted"))
                        assert (res["groups"]["XOR3"]["K0"]["refuted_instances"] == ["XOR3_1"]) == refuted, label
                        vt = res["verdict_v5"]["per_tag"].get("XOR3", {})
                        assert vt.get("refuted", 0) == int(refuted), (label, vt)
                        n_cases += 1
    V._REGEN_V5.clear()
    assert n_cases == 64

def test_v5_pins_guard_in_the_analysis():
    """Campaign mode refuses when a file of MUST_BE_PINNED_V5 is missing from FREEZE_PINS.json or pinned with another
    sha256. campaign.pins_check is stubbed (a clean tree, no mismatch outside the v5 files) and PINS points to a pins
    file outside the tree. A missing pin is refused by the v5 guard (campaign.py's must-be-pinned list does not name
    it); a changed one by campaign.pins_refusal first, and by the v5 guard as well."""
    import tempfile
    top = V.HERE.parents[1]
    old_pins, old_check = V.CP.PINS, V.CP.pins_check
    with tempfile.TemporaryDirectory() as d:
        root, out = Path(d) / "root", Path(d) / "out"
        root.mkdir()
        pins = json.loads(old_pins.read_text())
        pins["groups"] = {k: {p: h for p, h in v.items() if p not in V.V5R.MUST_BE_PINNED_V5}
                          for k, v in pins["groups"].items()}
        pins["groups"]["v5"] = {p: V.sha(top / p) for p in V.V5R.MUST_BE_PINNED_V5}
        gone = "research/layered-networks/stage_d7.py"
        f = Path(d) / "FREEZE_PINS.json"
        try:
            V.CP.PINS = f
            for change, mismatched, word in (("drop", [], "v5 files not in FREEZE_PINS.json"), ("hash", [gone], "differ from")):
                p2 = json.loads(json.dumps(pins))
                if change == "drop":
                    del p2["groups"]["v5"][gone]
                else:
                    p2["groups"]["v5"][gone] = "0" * 64
                f.write_text(json.dumps(p2))
                V.CP.pins_check = lambda m=mismatched: dict(mismatched=m, not_pinned=[], tree_clean=True,
                                                            tree_commit="0" * 40, pins_sha256="0" * 64)
                try:
                    V.main("campaign", str(out), str(root))
                    raise AssertionError("campaign mode was expected to refuse")
                except SystemExit as e:
                    assert word in str(e) and gone in str(e), (change, str(e)[:300])
        finally:
            V.CP.PINS, V.CP.pins_check = old_pins, old_check


def stopped_inst(root, name, out_of_range):
    """An N0 stopped by its own check, in the form the real chain leaves it: step N0 "failed" (exit 1), no C0, and a
    PARTIAL noisy_record.json (the run ended inside its second slot: that slot's c1_0 read has one arrival recorded,
    the other None; the later slots are absent). OUT_OF_RANGE puts the one recorded arrival of slot 0's second port
    outside its sealed range."""
    inst(root, name, True)
    d = Path(root) / name
    T = 100
    rec = dict(status="failed: stopped: a cell fired twice",
               lessons=[dict(layer=1, cell=0, group=0, round=0, slot=0), dict(layer=1, cell=0, group=0, round=1, slot=1)],
               slots=[dict(kind="lesson", T=T, reads=[dict(layer=1, index=0, emission=None,
                                                           arrivals=[T + 11200, T + (13200 if out_of_range else 12800)])]),
                      dict(kind="lesson", T=T + 50000, reads=[dict(layer=1, index=0, emission=None,
                                                                    arrivals=[T + 50000 + 11200, None])])])
    (d / "N0" / "noisy_record.json").write_text(json.dumps(rec))
    (d / "status.json").write_text(json.dumps(dict(steps={"N0": dict(status="failed", why="exit 1")})))


def test_n0_stopped_by_its_own_check_in_its_real_form():
    """The real form of a stop by own check (N0 failed, no C0, a partial record): its dates are judged on what the
    record holds. One recorded arrival out of range: premise violated, not counted, flagged at the top and published
    first. Only in-range arrivals before the stop: counted refuted, the dates "not verified", with the arrivals
    observed and the targeted reads without arrivals listed. In both, no letter is verified in the measures."""
    import report_v5 as RV
    import arrival_bound as A_
    with tempfile.TemporaryDirectory() as t:
        stopped_inst(t, "XOR3_8", out_of_range=False)
        stopped_inst(t, "XOR3_9", out_of_range=True)
        stop = dict(run_kind="noiseless", verdict=None, stopped_by_own_check=True, why="stopped: a cell fired twice")
        rows = [dict(machine="K03", instance=n, group="XOR3", seed=int(n[-1]),
                     K0=dict(counted=True, refuted=True, stopped_by_own_check=True), comparisons=dict(C0=dict(stop)))
                for n in ("XOR3_8", "XOR3_9")]
        res = V.layer_v5(dict(instances=rows, groups={"XOR3": {"K0": {}, "K3": {}}}, run_failed=[], thresholds=TH),
                         {"K03": dict(R=FakeRoot(t))})
        vt = res["verdict_v5"]
        assert vt["per_tag"]["XOR3"] == dict(counted=1, held=0, refuted=1, verdict="refuted"), vt
        assert vt["excluded"] == [dict(id="XOR3_9", cause="premise_violated", detail="stopped: a cell fired twice")], vt
        assert vt["published"] == ["XOR3_9", "XOR3_8"]
        # XOR3_9, stopped by its own check WITH a recorded arrival out of range: both facts, and "not counted", everywhere
        r9 = res["instances"][1]
        assert r9["K0"] == dict(counted=False, premise_violated=True, stopped_by_own_check=True), r9["K0"]
        assert r9["v5"]["status"] == "premise_violated" and r9["v5"]["N0_stopped_by_own_check"] is True
        assert r9["v5"]["enters_refutation_count"] is False and r9["v5"]["N0_outside"], r9["v5"]
        assert r9["v5"]["published"]["stopped_by_own_check"] is True and r9["v5"]["published"]["outside"], r9["v5"]
        top9 = [m for m in res["machines_attention"] if "XOR3_9" in m]
        assert len(top9) == 1 and "STOP BY ITS OWN CHECK" in top9[0] and "1 out of range" in top9[0] and \
            "does NOT enter the group's refutation count" in top9[0], top9
        assert res["instances"][0]["v5"]["enters_refutation_count"] is True
        assert any(m.startswith("PREMISE VIOLATED WITH A STOP BY ITS OWN CHECK: XOR3_9") for m in res["machines_attention"])
        assert not any("XOR3_8" in m for m in res["machines_attention"]), res["machines_attention"]   # flag: out of range only
        r8 = res["instances"][0]
        assert r8["K0"]["refuted"] is True and r8["K0"]["counted"] is True and not r8["K0"].get("premise_violated"), r8["K0"]
        assert r8["v5"]["status"] == "eligible" and r8["v5"]["N0_arrivals_in_range"] == "not verified", r8["v5"]
        assert [(x["slot"], x["port"]) for x in r8["v5"]["N0_partial"]["arrivals_observed"]] == [(0, 1), (0, 2), (1, 1)]
        assert any(m["round"] == 1 for m in r8["v5"]["N0_partial"]["reads_without_arrivals"]), r8["v5"]["N0_partial"]
        assert V.verdict_input(r8)["N0"] == "stopped_by_check" and V.verdict_input(r8)["premise_violated"] is False
        assert res["instances"][1]["v5"]["status"] == "premise_violated"
        res2 = V.layer_counts_v5(res, None)                   # the counts and the group verdict RESULTS.json carries
        c = res2["counts"]["XOR3"]["K0"]
        assert [x["instance"] for x in c["refuted_stopped_by_own_check"]["list"]] == ["XOR3_8"], c
        pv = c["premise_violated"]["list"]
        assert [x["instance"] for x in pv] == ["XOR3_9"] and pv[0]["stopped_by_own_check"] is True and \
            pv[0]["enters_refutation_count"] is False and pv[0]["outside"], pv
        assert c["counted"] == 1
        g = res2["groups"]["XOR3"]["K0"]
        assert g["refuted_instances"] == ["XOR3_8"] and g["counted"] == 1 and "refuted" in g["verdict"], g
        # RESULTS.json is canon(res): the same objects, so every place above is what it publishes
        pub = json.loads(V.canon(res2))
        assert pub["verdict_v5"]["excluded"][0]["id"] == "XOR3_9" and pub["verdict_v5"]["published"][0] == "XOR3_9"
        assert [x["instance"] for x in pub["counts"]["XOR3"]["K0"]["premise_violated"]["list"]] == ["XOR3_9"]
        assert next(r for r in pub["instances"] if r["instance"] == "XOR3_9")["v5"]["enters_refutation_count"] is False
        pred = json.loads((Path(t) / "XOR3_8" / "seal" / "XOR3_8.json").read_text())
        st = json.loads((Path(t) / "XOR3_8" / "status.json").read_text())
        n0 = RV.instance_report("XOR3_8", pred, Path(t) / "XOR3_8", st)["rounds"]["N0"]
        assert n0["finished"] is False and n0["partial"] is True and n0["arrivals_in_range"] == RV.NOT_VERIFIED, n0
        assert n0["arrivals"] == 3 and not n0["outside"] and all(x["in_range"] for x in n0["arrivals_observed"]), n0
        assert [(x["slot"], x["port"]) for x in n0["arrivals_observed"]] == [(0, 1), (0, 2), (1, 1)]
        assert any(m["kind"] == "lesson" and m["round"] == 1 and m["slot"] == 1 for m in n0["reads_without_arrivals"]), n0
        assert "announced" not in n0 and "symbol_mismatches" not in n0                 # no letter read
        # k of n: the present arrival pair is judged, the cut read is not; the N0 stop status is kept
        assert (n0["reads_judged"], n0["reads_planned"]) == (n0["reads_planned"] - len(n0["reads_without_arrivals"]),
                                                             len(RV.targeted_reads(pred))), n0
        assert n0["reads_judged"] >= 1 and n0["reads_judged"] < n0["reads_planned"], n0
        assert n0["reads_line"] == f"{n0['reads_judged']} reads judged out of {n0['reads_planned']} planned"
        assert n0["cause"] == "exit 1" and st["steps"]["N0"]["status"] == "failed" and "C0" not in st["steps"]
        assert r8["v5"]["N0_partial"]["reads_line"] == n0["reads_line"] and r8["v5"]["N0_partial"]["N0_step"] == "exit 1"
        n9 = RV.instance_report("XOR3_9", json.loads((Path(t) / "XOR3_9" / "seal" / "XOR3_9.json").read_text()),
                                Path(t) / "XOR3_9", st)["rounds"]["N0"]
        assert n9["arrivals_in_range"] is False and n9["outside"][0]["observed_rel_ns"] == 13200, n9
        assert A_.check_record(json.loads((Path(t) / "XOR3_8" / "N0" / "noisy_record.json").read_text()),
                               pred["v5"]["arrival_ranges"]["cells"])["arrivals"] == 3        # check_record, partial record
        m = res["measures_v5"]["headline"]
        assert m["accuracy"]["den"] == 0 and m["issued_not_verified"] >= 1, m          # issued, never verified


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
