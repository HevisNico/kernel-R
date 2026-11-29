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


def row(a, o):
    return dict(cell="c1_0", group=0, round=0, slot=0, announced=a, observed=o)


def test_measures_denominators():
    reps = [rep("XOR3", 1, True, [row("s", "s"), row("F", "F")]),
            rep("XOR3", 2, True, [row("F", "s"), row("?", "F")]),
            rep("XOR3", 3, False, [row("F", "F")]),
            rep("NOT1", 4, True, [row("F", "F")])]
    m = R.measures(reps, True)
    assert (m["coverage"]["num"], m["coverage"]["den"]) == (3, 4)
    assert (m["accuracy"]["num"], m["accuracy"]["den"]) == (2, 3)
    assert (m["per_network_agreement"]["num"], m["per_network_agreement"]["den"]) == (1, 2)
    m = R.measures(reps, False)
    assert m["coverage"]["den"] == 5 and m["networks_entirely_in_abstention"] == 1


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


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
