"""Bounds and nominal immediate-wire constructions for speed.tex.

Python 3.10+, standard library. The terminal crossing estimates use
Newton only for candidate endpoints. All certificates check strict signs
by the outward Decimal intervals of trace.py. No sampled clock data.
"""
from decimal import Decimal as D, localcontext
from pathlib import Path
from runpy import run_path
from functools import lru_cache

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, h = lib["Box"], lib["h"]


def mid(x):
    return (x.lo+x.hi)/2


def show(x):
    assert x.hi-x.lo < D("1e-40")
    return f"{mid(x):.12f}"


def root(gain, x, guess):
    """First crossing of x exp(-t/2) + gain h(t) = .9."""
    t = D(guess)
    a, g, q = mid(A), mid(gain), mid(x)
    for _ in range(10):
        p, r = (-a*t).exp(), (-t/2).exp()
        y = q*r+g*a/(a-D(".5"))*(r-p)
        t -= (y-D(".9"))/(g*a*p-y/2)
    lo, hi = t-D("1e-100"), t+D("1e-100")

    def value(u):
        return x*(-u/2).exp()+gain*h(u)
    assert 0 < lo < hi < 1 and x < ".9"
    assert value(Box(lo)) < ".9" < value(Box(hi))
    # On a single pulse the derivative times exp(t/2) decreases.
    assert gain*A*(-A*hi).exp() > ".45"
    return Box(lo,hi)


@lru_cache(maxsize=None)
def terminal(m):
    assert m >= 2 and m*tau > "1.25"
    x = D(".3")*H*((1-m*tau)/2).exp()
    g = D("1.5")+G
    assert x+g*h(Box(".04")) < ".9"
    return root(g, x, ".43")


def design(target, width):
    """Number of slow blocks of each size. Returns integer wiring only."""
    indices = []
    error = target
    m = 2
    while True:
        step = terminal(m+1)-terminal(m)
        assert step > 0
        count = int(mid(error)/mid(step))
        assert count >= 0
        indices.append(count)
        error = error-count*step
        if step < width:
            return indices
        m += 1


def read_lanes(patterns):
    """Reconstruct total times from the two sets of slow tap choices.
    All three lanes use the same number of blocks of each size.
    """
    lanes = [Box(0) for _ in range(3)]
    length = 0
    assert len(patterns[0]) == len(patterns[1])
    for m, (b,c) in enumerate(zip(*patterns),2):
        cap = max(b,c)
        if cap == 0:
            continue
        length += (m+2)*cap
        for i,k in enumerate([0,b,c]):
            lanes[i] += (m+1)*cap*tau+k*terminal(m+1)+(cap-k)*terminal(m)
    return lanes, length


def cascade(n, budget):
    # The targets are used only to choose the wiring. Every subsequent
    # inequality uses dates obtained from the integer block multiplicities.
    r = budget/2
    fraction = Box(1)
    for _ in range(n):
        fraction *= D(".88")
    w = D(".02")*r*fraction
    pattern = [design(t,w/10) for t in (critical+w,critical+w+1-r)]
    (a,b,c), size = read_lanes(pattern)
    gap, head = b-a, 1-(c-b)
    assert critical < gap < "1.95" and 0 < head < budget
    shortfall = D(".9")-H*(D("1.5")+D(".3")*(-gap/2).exp())
    assert shortfall > 0 and shortfall < D(".009")*head*fraction
    # All OFF relays stay silent even with a guard lowered by eta.
    # In ON certify all crossings even with the highest allowed guard.
    eta = shortfall/2
    assert 0 < eta < shortfall and D(".3")*H < D(".9")-eta
    assert shortfall+eta < D(".009")*head*fraction
    assert head < ".02"
    # At remaining times r_i=.88^i r_0 every one of the first i relays
    # must have fired. No time stepping or repeated ill-conditioned roots.
    remaining = head
    for _ in range(n):
        assert D(".74")*D(".12")*remaining > shortfall+eta+D(".09")*D(".88")*remaining
        remaining *= D(".88")
    print(f"{n:4} relays  window < {budget}  nodes per timing lane {size}"
          f"  leading time {mid(head):.6E}  OFF deficit {mid(shortfall):.6E}")
    return pattern


def constants():
    global A, H, tau, G, critical
    lib["configure"]()
    A, H = Box(4).ln(), h(Box(1))
    G = D(".3")*Box(".6").exp()
    tau = root(Box("1.8"), Box(0), ".66")
    cold = root(Box(12), Box(0), ".057")
    rmin = 1+Box("2.5").ln()/D("1.1")
    assert cold < ".1" and cold > ".04"
    assert 32*cold < rmin < 33*cold and 34*cold > "1.25"
    assert A*(-D(".1")*A).exp()-h(Box(".1"))/2 > A*(-D(".9")*A).exp()
    print("Ordinary triplet latency", show(tau))
    print("From rest at cap", show(cold), "relays per unit", show(1/cold))
    print("Recovery plus charging", show(rmin+cold), "rate ceiling",show(1/(rmin+cold)))
    # Symmetric first-firing threshold uncertainty of +/-0.01.
    assert 12*h(Box(".00120361")) < ".02" < 12*h(Box(".00120362"))
    assert 1024*D(".00120361") > D("1.23249")
    # Full gain preparation, including variation of echo phase.
    assert D(".9")*Box("-8.825").exp() < ".001"
    assert D(".001")+12*h(Box(".04")) < ".9" < D("1.8")*h(Box(".667"))
    assert rmin+D(".04")-D("1.35") > ".52"
    assert 4*(-A*D(".52")).exp()*h(Box(".48")) < ".83"
    assert rmin+D(".667")-D("1.32") < "1.20"
    dose = D(".8")*((-A*D(".10")/D(".15")).exp()-D(".25"))
    assert dose > ".117" and D(".3")*(23*dose).exp() > 4
    assert 1+Box("2.5").ln()/D(".08") < 13

    critical = -2*((D(".9")/H-D("1.5"))/D(".3")).ln()
    assert "1.93" < critical < "1.94"
    slope = D("1.5")*A/4-D(".45")
    # For B below 1.95 the background derivative on [.98,1] is
    # largest at .98 in the slowest-to-charge case B=1.95.
    y = D(".3")*H*Box("-.965").exp()+D("1.5")*h(Box(".98"))
    assert D("1.5")*A*(-A*D(".98")).exp()-y/2 < ".09"
    assert G*h(Box(".02")) > D(".74")*D(".02")
    assert D(".74")*D(".12")-D(".09")*D(".88") > D(".009")
    assert slope > 0 and D("1.5")*H < ".9"
    print("Critical preparation gap",show(critical), "slope floor",show(slope))
    print("Asymptotic deficit factor",show(G*A/(G*A+slope)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 125
        constants()
        for depth, deadline in ((8,".02"), (64,".01"), (256,".0001"), (1024,".000001")):
            cascade(depth, D(deadline))
