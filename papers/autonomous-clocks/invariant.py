"""Interval checks for What can a changing clock still tell us?

Standard library, Python 3.10+. Requires the neighbouring trace.py.
The finite prefix and inequalities support the induction in invariant.tex.
No input dates are read from the floating-point graph replay.
"""
from decimal import Decimal as D, localcontext
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, h, crossing, Cell = (lib[k] for k in ("Box","h","crossing","Cell"))


def solve(g):
    return crossing(lambda t: g*h(t), D(".04"), D(1))


def fmt(v):
    assert v.hi-v.lo < D("1e-10")
    return f"{(v.lo+v.hi)/2:.9f}"


def window(g, x, lo, hi):
    def value(t):
        return x*(-t/2).exp()+g*h(t)
    assert x < ".3" and g*A/4 > ".45"
    assert value(Box(lo)) < ".9" < value(Box(hi)), (lo, hi,
        value(Box(lo)).report(), value(Box(hi)).report())
    return Box(lo,hi)


def source():
    # A prior M or L+M contact. It is the only preparatory pulse at
    # a terminal. Every such contact precedes the first triplet by >=30 tau.
    assert D("1.5")*H < ".9"
    x = Box(0,".00007")
    assert D("1.5")*H*((1-30*tau)/2).exp() < x.hi
    g = D(".6")+D("1.2")*Box(".6").exp()
    j = D(".3")+D("1.5")*Box(".6").exp()
    m = window(g, x, ".3115",".3116")
    w = window(j, x, ".2772",".2774")
    print("Ordinary triplet", fmt(tau))
    print("Prepared triplets after first clearing", fmt(solve(g)),fmt(solve(j)))
    first, other = 25*tau, 33*tau+Box(w.lo,m.hi)
    assert first > "16.66" and other > 22
    assert first-tau > R0 and other-tau > R0
    assert first-D(".51")-D(".001") > 16
    assert 4*(tau-m)+w-m > "1.29" and 4*(tau-m)+m-w < "1.46"
    print("First source gap",fmt(first),"other enclosed by",other.report())
    print("Strict leads enclosed by",(4*(tau-m)+Box("-.0344",".0344")).report())
    return first, other


def hidden(gaps):
    # G gets a triplet and a single echo. The two sides of the
    # triplet have protected ERROR and never acquire a dose.
    cell, t = Cell(), Box(0)
    for n in range(12):
        g = cell.g
        cell.g = g+D(".6")
        assert cell.open is None or t > cell.open
        u = cell.read(t)
        assert u is not None and ".164" < u < ".667"
        cell.g = g
        assert cell.read(t+2*tau) is None
        if n in (0, 8, 9, 10, 11):
            print("Pulse",n,"latency",fmt(u),"post-echo gain",fmt(cell.g),"b",cell.b)
        if n == 11:
            assert cell.g.lo == cell.g.hi == 4 and cell.b == D("1.1")
        if n < 11:
            # Until echo 11 there is no surviving charge. A common
            # translation between successive batches can be dropped.
            assert cell.lag > 1 and cell.left.hi == 0
            assert cell.open-t < gaps[0]
            t = t+gaps[0]
    assert cell.open-t < gaps[0]
    first = cell.left*((1-gaps[1]+2*tau)/2).exp()
    window(Box("4.6"), first, ".164",".165")
    print("Pulse 12 enters (.164,.165).")

    # Re-enclose from the last firing, discarding common date uncertainty.
    band = Box(".164",".165")
    z = R+band-2*tau
    assert 2*tau > "1.25" and ".66" < z < ".67"
    tail = 4*(-A*z).exp()*h(1-z)
    assert tail < ".9"
    for gap, lo, hi in zip(gaps, (".164620",".164698"), (".164624",".164704")):
        x = tail*((1-gap+2*tau)/2).exp()
        new = window(Box("4.6"), x, lo, hi)
        assert new > band.lo and new < band.hi
        print("Next latency in", new.report())
    assert D(".164698")-D(".164624") > D(".00007")


def order():
    # The first side pulse can encounter only a small old tail.
    x = Box(0,".0011")
    assert D(".9")*Box("-6.77").exp() < x.hi
    assert R0+1 < D("16")-D("1.46")
    g = [D(".3")*Box(str(v)).exp() for v in ("0",".6","1.2","1.8")]
    assert g[2]*H+x < ".9"
    early = window(g[3], x, ".64", ".655")
    assert g[3] < 4
    # Both sides used at a tie. Initial side histories are 0 or 1 dose.
    for i,j in [(0,0),(0,1),(1,1)]:
        for k in range(3):
            both = g[i+k]+g[j+k]
            if both*H > ".9":
                assert both*h(Box(".04"))+x < ".9"
                assert i+k <= 3 and j+k <= 3
                break
            assert both*H+x < ".9"
        else:
            raise AssertionError("tie")
    # A silent first input has at most g[2]. Even the second cannot
    # fire during MARK. A firing ends further learning on its own port.
    assert x+g[2]*H+4*h(Box(".04")) < ".9"
    s = Box("1.29","1.46")
    assert s+D(".04") < early+1
    z = R+early-s
    assert 1 < z < "1.20"
    dose = D(".8")*((-A*D(".1")/D(".15")).exp()-D(".25"))
    assert dose > ".117" and D(".3")*Box(str(D(".117")*23)).exp() > 4
    print("First port",fmt(g[3]),"late lag at cap",z.report())
    print("At least .117 log gain per late pulse from pair 14. Cap by pair 36.")
    # Reverse twice. The new first port has gain 4. Even at full gain
    # the late port stays silent and its entire ERROR dose is exposed.
    fast = window(Box(4), x, ".193",".195")
    lag = R+fast-s
    assert ".56" < lag < ".75"
    assert 4*(-A*Box(".56")).exp()*h(Box(".44")) < ".9"
    assert g[3]*Box("1.2").exp() > 4
    print("After reversal, both sides at cap after two more pairs.")


def indices():
    # Abstract event streams, separate from the R simulation. All times
    # are integers. Transport compares ordered arrivals to destination ticks.
    from bisect import bisect_right
    from math import isqrt
    def transport(xs, ys, delays):
        arrivals = [t+delays[n%len(delays)] for n,t in enumerate(xs)]
        assert all(i < j for i,j in zip(arrivals,arrivals[1:]))
        return [bisect_right(ys,t)-1 for t in arrivals]
    def discrepancy(f, g, n):
        return max(abs(f[i]-g[i]) for i in range(n))

    # Blocks alternate gaps 4 and 8. The length of a new block grows
    # faster than the entire preceding history.
    b = [0]
    a = list(range(0,600000,4))
    c = [5*n+(n%3) for n in range(150000)]
    for k in range(5):
        gap = 4+4*(k%2)
        for _ in range(2**(2**k)):
            b.append(b[-1]+gap)
        print("Block", k, "A index",b[-1]//4,"B index",len(b)-1)
    n = 40000
    ab = transport(a,b,[2,4,5,3])
    bc = transport(b,c,[6,3,5])
    ca = transport(c,a,[1,3,2])
    loop = [ca[bc[ab[i]]] for i in range(n)]
    assert ab[n] < len(b)-1 and bc[ab[n]] < len(c)-1
    assert discrepancy(loop, range(n), n) <= 6

    # A common nonuniform change of time, bounded jitter and new links.
    def alter(xs,phase):
        return [2*t+t//9+(i+phase)%3 for i,t in enumerate(xs)]
    changed = transport(alter(a,1),alter(b,0),[6,5,4])
    assert discrepancy(ab,changed,n) <= 2
    print("Maximum loop index discrepancy",discrepancy(loop,range(n),n))
    print("Maximum difference after time change",discrepancy(ab,changed,n))

    # Same mean period, growing index shift. Exact at a sequence of squares.
    d = [4*(k+isqrt(k)) for k in range(50001)]
    ad = transport(a[:50000],d,[1])
    for m in (1,10,100,200):
        assert ad[m*m+m] == m*m
    print("Same mean period. At A index 40200 the second clock reads",ad[40200])


def main():
    global A, tau, H, R, R0
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        lib["configure"]()
        A = Box(4).ln()
        tau, H = solve(D("1.8")), h(Box(1))
        R, R0 = (1+Box("2.5").ln()/D(b) for b in ("1.1",".08"))
        hidden(source())
        order()
        indices()


if __name__ == "__main__":
    main()
