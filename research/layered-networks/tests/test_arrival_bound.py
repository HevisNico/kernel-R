"""Tests of arrival_bound.py (no simulation). Run: python3 -B tests/test_arrival_bound.py"""
from fractions import Fraction as F
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import arrival_bound as A  # noqa: E402
import spec as specmod  # noqa: E402

S = specmod.load(HERE / "specs" / "xor3.json")


def gate(**emit_tu):
    return dict(inverters={n: dict(measures=dict(K0=dict(emit=e))) for n, e in emit_tu.items()})


def test_constants_match_run_py():
    assert A.C == dict(tu_ns=20000, grid_ns=400, delta_ns=2400, direct_ns=11200)


def test_arrival_inclusive_ceiling():
    assert A.arrival_rel(10400) == 12800                   # latch + delta exactly on a step: that step (>=)
    assert A.arrival_rel(F(104001, 10)) == 13200           # 0.1 ns past it: the next step
    assert A.arrival_rel(10000) == 12400 and A.arrival_rel(F(100001, 10)) == 12800


def test_latch_unrounded_from_gate():
    L = A.inverter_latches(gate(n0="512259/1000000", n1="1/2"))
    assert L == dict(n0=F(512259, 1000000) * 20000, n1=F(10000)) and L["n0"] == F(1024518, 100)


def test_bound_a_at_10750():
    ok, _ = A.bound_a(dict(n0=F(10750), n1=F(10000)))      # 10 750 + 50 = 10 800: not over
    assert ok
    ok, rows = A.bound_a(dict(n0=F(1075001, 100), n1=F(10000)))
    assert not ok and rows[0]["over"] and not rows[1]["over"]


def test_ranges_one_or_two_instants():
    assert A.port_range(F(10200)) == [12800]                       # 10 150 .. 10 250: one step
    assert A.port_range(F(10380)) == [12800, 13200]                # 10 330 .. 10 430: straddles 10 400
    assert A.port_range(F(10350)) == [12800]                       # 10 300 .. 10 400: the top end ON the step
    assert A.port_range(F(103501, 10)) == [12800, 13200]           # just above: two instants
    assert A.port_range(F(10450)) == [12800, 13200]                # 10 400 .. 10 500: bottom end ON the step
    assert A.port_range(F(104501, 10)) == [13200]                  # just above: one instant


def test_first_layer_ranges_xor3():
    rg = A.first_layer_ranges(S, dict(n0=F(10380), n1=F(10200)))
    assert rg == {"c1_0": [[11200], [12800]], "c1_1": [[12800, 13200], [11200]]}   # c1_0 <- (x0, n1), c1_1 <- (n0, x1)
    assert A.near_step(dict(n0=F(10380), n1=F(10200))) == ["n0"]


def test_announce_same_and_different_answers():
    sep = lambda a: abs(a[0] - a[1])
    same = lambda a: "F" if sep(a) <= 2000 else "s"
    split = lambda a: "F" if sep(a) <= 1600 else "s"
    assert A.announce([[11200], [12800, 13200]], same) == "F"      # two instants, one answer: stays eligible
    assert A.announce([[11200], [12800, 13200]], split) == "abstention"
    assert A.announce([[11200], [12800]], split) == "F"


def record(slots, lessons=()):
    return dict(slots=slots, lessons=list(lessons))


def slot(kind, T, arrivals0, arrivals1=(None, None), em0=None):
    return dict(kind=kind, T=T, inv=[], reads=[dict(layer=1, index=0, arrivals=list(arrivals0), emission=em0),
                                               dict(layer=1, index=1, arrivals=list(arrivals1), emission=None),
                                               dict(layer=2, index=0, arrivals=[T + 99999, None], emission=None)])


def test_bound_b_dates_only_and_outside_with_right_symbol():
    rg = A.first_layer_ranges(S, dict(n0=F(10200), n1=F(10200)))
    T = 1000100
    ok = record([slot("lesson", T, (T + 11200, T + 12800), em0=1)])
    b = A.check_record(ok, rg)
    assert not b["premise_violated"] and b["arrivals"] == 2          # the layer-2 arrival is not bounded
    bad = record([slot("lesson", T, (T + 11200, T + 13200), em0=1)],
                 lessons=[dict(layer=1, cell=0, group=0, round=0, slot=0)])
    b = A.check_record(bad, rg)
    assert b["premise_violated"] and b["outside"][0]["observed_rel_ns"] == 13200 and b["outside"][0]["port"] == 2
    sy = A.symbols(bad, {"1/0/0": "F"})                              # the symbol is right, the premise still fails
    assert sy[0]["matches"] is True


def test_skew_slots_not_checked():
    rg = A.first_layer_ranges(S, dict(n0=F(10200), n1=F(10200)))
    T = 1000100
    b = A.check_record(record([slot("skew", T, (T + 11200, T + 51200))]), rg)
    assert not b["premise_violated"] and b["arrivals"] == 0 and len(b["skew_not_checked"]) == 2


def test_symbols_extra_letter_and_no_word():
    T = 100
    rec = record([slot("lesson", T, (None, None)), slot("lesson", T, (None, None), em0=1)],
                 lessons=[dict(layer=1, cell=0, group=0, round=0, slot=0), dict(layer=1, cell=0, group=0, round=1, slot=1)])
    sy = A.symbols(rec, {"1/0/0": "s"})
    assert [x["matches"] for x in sy] == [True, False] and sy[1]["sealed"] is None
    assert [x["matches"] for x in A.symbols(rec, {})] == [None, None]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")
