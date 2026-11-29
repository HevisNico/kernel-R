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
    assert h["networks_entirely_in_abstention"] == 2                                      # X and the lost machine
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
        pred = dict(tag="NOT1", seed=1, eligible_K0=True, room_K3=False, prediction=None, code={"stage_d6.py": "x"})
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


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
