"""Tests of report_v5.py and stage_d7.fields (no simulation). Run: python3 -B tests/test_report_v5.py"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import report_v5 as R  # noqa: E402
import stage_d7  # noqa: E402
import spec as specmod  # noqa: E402


def rep(tag, seed, eligible, n0_rows, rounds_done=(True, True, True), designated=None):
    rr = {"N0": dict(finished=True, compared=True, announced=n0_rows, symbol_mismatches=[], arrivals_in_range=True)}
    for n, ok in zip((1, 2, 3), rounds_done):
        rr[f"N{n}"] = dict(finished=ok, compared=ok, symbol_mismatches=[], arrivals_in_range=True if ok else None,
                           **({} if ok else dict(cause="exit 1")))
    return dict(instance=f"{tag}_{seed}", tag=tag, seed=seed, eligible=eligible,
                designated_noisy=eligible if designated is None else designated, rounds=rr)


def row(a, o, sealed=None):
    return dict(cell="c1_0", group=0, round=0, slot=0, announced=a, observed=o,
                sealed=sealed or (a if a in ("F", "s") else "F"))


def tgt(cell, rnd, ann, sealed=None, cause=None, kind="lesson"):
    d = dict(kind=kind, cell=cell, sealed=sealed or ann or "F", announced=ann, cause=cause)
    d.update(group=0, round=rnd) if kind == "lesson" else d.update(pattern=str(rnd))
    return d


def obs(cell, rnd, o, kind="lesson"):
    d = dict(kind=kind, cell=cell, observed=o, announced="x")
    d.update(group=0, round=rnd) if kind == "lesson" else d.update(pattern=str(rnd))
    return d


def net(seed, eligible, targeted, observed, n0=True):
    r = rep("XOR3", seed, eligible, observed)
    r["targeted"] = targeted
    if not n0:
        del r["rounds"]["N0"]["announced"]
    return r


def test_measures_decisions():
    A = net(1, True, [tgt("c1_0", 0, "s"), tgt("c1_0", 1, "F"), tgt("c1_0", 1, "F", kind="test")],
            [obs("c1_0", 0, "s"), obs("c1_0", 1, "F"), obs("c1_0", 1, "F", kind="test")])             # agreeing
    D = net(2, True, [tgt("c1_0", 0, "s"), tgt("c1_0", 1, "F")], [obs("c1_0", 0, "F"), obs("c1_0", 1, "F")])  # one wrong
    I = net(3, True, [tgt("c1_0", 0, "s"), tgt("c1_0", 1, "F")], [obs("c1_0", 0, "s")])                   # one unverified
    X = net(4, False, [tgt("c1_0", 0, None, "s", R.ABSTAIN), tgt("c1_0", 1, None, "F", R.ABSTAIN)],
            [obs("c1_0", 0, "s"), obs("c1_0", 1, "F")])                                                    # abstains
    L = R.failed_instance_report("XOR3_5", "XOR3", 5)                                                     # machine down
    m = R.measures([A, D, I, X, L])
    h = m["headline"]
    n_lost = len(L["targeted"])
    assert n_lost == 6 and all(t["cause"] == R.FAILURE for t in L["targeted"])          # 2 x hold + 2 test reads
    assert (h["coverage"]["num"], h["coverage"]["den"]) == (7, 7 + 2 + n_lost)
    assert h["coverage_detail"] == dict(abstention_by_the_rule=2, no_prediction_produced_because_of_a_failure=n_lost)
    assert (h["accuracy"]["num"], h["accuracy"]["den"]) == (5, 6) and h["issued_not_verified"] == 1
    pn = h["per_network"]
    assert pn["denominator_networks_with_a_prediction"] == 3
    assert pn["lists"]["agreeing"] == ["XOR3_1"] and pn["lists"]["disagreeing"] == ["XOR3_2"]
    assert pn["lists"]["incompletely_verified"] == ["XOR3_3"]
    assert h["networks_entirely_in_abstention"] == 1 and pn["lists"]["entirely_in_abstention"] != [L["instance"]]
    assert h["networks_with_no_prediction_because_of_a_failure"] == 1                   # the lost machine, apart
    assert pn["lists"]["no_prediction_because_of_a_failure"] == [L["instance"]]
    assert m["F_letters_only"]["coverage"]["den"] == 2 + 1 + 1 + 1 and m["s_letters_only"]["accuracy"]["num"] == 2


def test_targeted_reads_from_the_protocol():
    t = R.targeted_reads(None)
    assert [(x["kind"], x["cell"]) for x in t].count(("test", "c1_0")) == 1
    assert {x.get("pattern") for x in t if x["kind"] == "test"} == {"1", "2"}       # c1_0 at x = 10, c1_1 at x = 01


def test_noise_counts_failed_round_kept_with_cause():
    reps = [rep("XOR3", 1, True, [], rounds_done=(True, False, True)), rep("XOR3", 2, False, [])]
    c = R.noise_counts(reps)
    assert c["N2"]["designated"] == 1 and c["N2"]["finished"] == 0 and c["N2"]["not_finished"][0]["cause"] == "exit 1"
    assert c["N1"]["finished"] == 1 and c["distinct_seeds"] == 1


def test_fields_non_xor3_designation_is_k0():
    s = specmod.load(HERE / "specs" / "not1.json")
    f = stage_d7.fields(s, {}, dict(eligible_K0=True, room_K3=False), None)
    assert f["designated_noisy"] is True and f["eligibility"]["eligible"] is True
    f = stage_d7.fields(s, {}, dict(eligible_K0=False, room_K3=True), None)
    assert f["designated_noisy"] is False


def test_augment_strip_is_byte_identical():
    import json, tempfile
    import stage_d
    with tempfile.TemporaryDirectory() as d:
        D = Path(d) / "D"
        D.mkdir()
        cfg = stage_d.sha256_file(HERE / "config.json")
        pred = dict(tag="NOT1", seed=1, eligible_K0=True, room_K3=False, prediction=None,
                    code={"stage_d6.py": "x", "config.json": cfg})
        before = stage_d.canon(pred)
        (D / "prediction.json").write_bytes(before)
        (D / "record.json").write_text("{}")
        rec_before = (D / "record.json").read_bytes()
        V = Path(d) / "V5"
        stage_d7.augment(HERE / "specs" / "not1.json", D, V)
        assert (D / "prediction.json").read_bytes() == before          # D/ is never written
        after = json.loads((V / "prediction.json").read_bytes())
        assert after["v5"]["designated_noisy"] is True
        after.pop("v5")
        for f in ("stage_d7.py", "arrival_bound.py", "eligibility_v5.py"):
            after["code"].pop(f)
        assert stage_d.canon(after) == before and (D / "record.json").read_bytes() == rec_before
        try:
            stage_d7.augment(HERE / "specs" / "not1.json", D, V)
            raise AssertionError("a second augment must refuse")
        except SystemExit as e:
            assert "written once" in str(e)
        D2 = Path(d) / "D2"                                            # a prediction sealed with another config.json
        D2.mkdir()
        (D2 / "prediction.json").write_bytes(stage_d.canon(dict(pred, code={"stage_d6.py": "x", "config.json": "0" * 64})))
        (D2 / "record.json").write_text("{}")
        try:
            stage_d7.augment(HERE / "specs" / "not1.json", D2, Path(d) / "V5b")
            raise AssertionError("must refuse another config.json")
        except SystemExit as e:
            assert "code.config.json" in str(e), e



def test_fields_stop_on_a_word_character_other_than_s_or_F():
    s = specmod.load(HERE / "specs" / "not1.json")
    for w in ("sFx", "sF ", "", None):
        if w == "":
            stage_d7.fields(s, {}, dict(eligible_K0=True, room_K3=False, prediction=dict(words={"1/0/0": w})), None)
            continue
        try:
            stage_d7.fields(s, {}, dict(eligible_K0=True, room_K3=False, prediction=dict(words={"1/0/0": w})), None)
            raise AssertionError(f"must stop on {w!r}")
        except SystemExit as e:
            assert "other than s or F" in str(e), e
    stage_d7.fields(s, {}, dict(eligible_K0=True, room_K3=False, prediction=dict(words={"1/0/0": "ssFF"})), None)


def test_missing_noisy_time_is_not_verified_never_in_range():
    """A designated seed whose N1 produced no observation: finished False, and its arrivals NOT VERIFIED, never in
    range; one outside arrival makes the seed outside."""
    def rep_(seed, n1):
        return dict(instance=f"XOR3_{seed}", seed=seed, designated_noisy=True,
                    rounds={"N0": dict(finished=True, compared=True, arrivals_in_range=True),
                            "N1": n1, "N2": dict(finished=True, compared=True, arrivals_in_range=True),
                            "N3": dict(finished=True, compared=True, arrivals_in_range=False)})
    reports = [rep_(1, dict(finished=False, compared=False, cause="status failed")),
               rep_(2, dict(finished=True, compared=True, arrivals_in_range=True))]
    c = R.noise_counts(reports)
    assert c["per_seed"]["1"]["N1"] == dict(finished=False, in_range=R.NOT_VERIFIED)
    assert c["per_seed"]["2"]["N1"] == dict(finished=True, in_range=True)
    assert c["per_seed"]["1"]["N3"]["in_range"] is False
    assert c["N1"]["arrivals_in_range"] == 1 and c["N1"]["arrivals_not_verified"] == 1 and c["N1"]["arrivals_outside"] == 0
    assert R.arrivals_verdict([]) == R.NOT_VERIFIED and R.arrivals_verdict([True, None]) == R.NOT_VERIFIED


def test_targeted_reads_stop_unless_one_lesson_word_per_cell():
    pred = dict(prediction=dict(words={"1/0/0": "ssFF", "1/0/1": "ssFF", "1/1/0": "ssFF"}, cells={}),
                v5=dict(eligibility=dict(eligible=True), announced={}))
    try:
        R.targeted_reads(pred)
        raise AssertionError("must stop")
    except SystemExit as e:
        assert "2 lesson words" in str(e), e
    c = R.noise_counts([dict(instance="XOR3_1", seed=1, designated_noisy=True,
                             rounds={f"N{n}": dict(finished=False, compared=False) for n in range(4)})])
    assert c["per_seed"]["1"]["N1"]["in_range"] == R.NOT_VERIFIED       # no round finished: never "in range"

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
