"""Tests of eligibility_v5.py (no simulation). Run: python3 -B tests/test_eligibility_v5.py"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import eligibility_v5 as E  # noqa: E402


def read(index, T, latch_rel=None, arr=(2400, 2400), emission=True):
    em = None if latch_rel is None and emission is True else (T + 99 if emission else None)
    if latch_rel is not None and emission is True:
        em = T + latch_rel + 300
    return dict(layer=1, index=index, arrivals=[None if a is None else T + a for a in arr],
                latch=None if latch_rel is None else T + latch_rel, emission=em)


def rec(*slots):
    return dict(slots=[dict(kind=k, T=T, reads=rs) for k, T, rs in slots])


def margin_latch(m):                  # latch after T giving margin m: 2400 + 20000 - latch = m
    return 22400 - m


def test_margin_formula_and_three_numbers():
    r = rec(("lesson", 100, [read(0, 100)]), ("lesson", 1100, [read(0, 1100, margin_latch(3000))]),
            ("lesson", 2100, [read(0, 2100, margin_latch(2500))]), ("test", 3100, [read(0, 3100, margin_latch(2000))]),
            ("scan", 4100, []))
    c = E.cell_margins(r, 0)
    assert c["ok"] and (c["first_F_margin_ns"], c["lesson_min_ns"], c["min_ns"]) == (3000, 2500, 2000)


def test_threshold_inclusive():
    assert E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(1580))])), 0)["ok"]
    assert not E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(1579))])), 0)["ok"]


def test_mandatory_a_two_F_straddling():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(1600))]),
                           ("lesson", 1000, [read(0, 1000, margin_latch(1570))])), 0)
    assert not c["ok"] and c["first_F_margin_ns"] == 1600 and c["min_ns"] == 1570


def test_mandatory_b_test_F_below_lesson_above():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(3000))]),
                           ("test", 1000, [read(0, 1000, margin_latch(1500))])), 0)
    assert not c["ok"] and c["lesson_min_ns"] == 3000 and c["min_ns"] == 1500


def test_off_schedule_not_measurable():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(3000), arr=(2400, 2800))])), 0)
    assert not c["measurable"] and not c["ok"] and "not [2400, 2400]" in c["why"][0]


def test_one_port_reads_ignored():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(100), arr=(2400, None))]),
                           ("lesson", 1000, [read(0, 1000, margin_latch(3000))])), 0)
    assert c["ok"] and c["min_ns"] == 3000


def test_emission_latch_mismatch():
    bad = read(0, 0, margin_latch(3000))
    bad["emission"] = None
    assert not E.cell_margins(rec(("lesson", 0, [bad])), 0)["measurable"]
    bad = read(0, 0)
    bad["emission"] = 5
    assert not E.cell_margins(rec(("lesson", 0, [bad])), 0)["measurable"]


def test_no_F_read():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0)])), 0)
    assert c["measurable"] and not c["ok"] and c["why"] == ["no two-port F read"]


def test_sFF_and_need3_judged_on_their_F_reads():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0)]), ("lesson", 1000, [read(0, 1000, margin_latch(2000))]),
                           ("lesson", 2000, [read(0, 2000, margin_latch(1900))])), 0)
    assert c["ok"] and c["first_F_margin_ns"] == 2000 and c["min_ns"] == 1900
    c = E.cell_margins(rec(*[("lesson", 1000 * k, [read(0, 1000 * k)]) for k in range(3)],
                           ("lesson", 3000, [read(0, 3000, margin_latch(1600))])), 0)
    assert c["ok"] and c["first_F_margin_ns"] == 1600          # need = 3: judged on its 4th read


def test_abnormal_word_loud():
    c = E.cell_margins(rec(("lesson", 0, [read(0, 0, margin_latch(4000))]), ("lesson", 1000, [read(0, 1000)])), 0)
    assert c["anomaly"] and not c["ok"] and c["why"][0].startswith("ABNORMAL WORD")


def test_instance_clauses():
    good = rec(("lesson", 0, [read(0, 0, margin_latch(3000)), read(1, 0, margin_latch(3000))]))
    gate = lambda e0, e1: dict(inverters=dict(n0=dict(measures=dict(K0=dict(emit=e0))),
                                              n1=dict(measures=dict(K0=dict(emit=e1)))))
    assert E.xor3_eligibility(good, dict(eligible_K0=True), gate("1/2", "1/2"))["eligible"]
    assert not E.xor3_eligibility(good, dict(eligible_K0=False), gate("1/2", "1/2"))["eligible"]
    el = E.xor3_eligibility(good, dict(eligible_K0=True), gate("43/80", "1/2"))     # n0 at 10 750: still in
    assert el["eligible"]
    el = E.xor3_eligibility(good, dict(eligible_K0=True), gate("430001/800000", "1/2"))
    assert not el["eligible"] and "n0" in el["why"][0]


def test_variant_and_schedules():
    assert E.variant(1580, 2000)[1] == "F" and E.variant(1000, 1600)[1] == "F"
    e, call = E.variant(1089, 2000)
    assert call == "abstention" and abs(e - (1089 - 1000 - 4 * E.K_VARIANT)) < 1e-9
    assert E.schedules(10200) == [12800] and E.schedules(10380) == [12800, 13200]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
