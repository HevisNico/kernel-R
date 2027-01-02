"""Interval checks for margin.tex. Python 3.10+, standard library.

The continuing result is an induction, not a long numerical orbit.
The tables propagate ratios over blocks of laps. In particular no pair of
absolute dates is subtracted to resolve a tiny late firing difference.
"""
from decimal import Decimal as D, localcontext, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, h, crossing, Cell = (lib[k] for k in ("Box", "h", "crossing", "Cell"))
g = D(".3")


def show(x):
    assert x.hi-x.lo < D("1e-14")
    return f"{(x.lo+x.hi)/2:.12f}"


def bounds(x):
    with localcontext() as ctx:
        ctx.rounding = ROUND_FLOOR
        low = f"{x.lo:.5E}"
        ctx.rounding = ROUND_CEILING
        high = f"{x.hi:.5E}"
    return f"[{low}, {high}]"


def root(G, x=Box(0)):
    assert x < ".9" and G*A/4 > ".45"
    return crossing(lambda t: x*(-t/2).exp()+G*h(t), D(".04"), D(1))


def slope(t):
    return A*(-A*t).exp()-h(t)/2


def echo(p):
    z = R-p
    assert 0 < z < 1
    return 4*(-A*z).exp()*h(1-z)


def start():
    global A, tau, R, R0, d, G, v, v0, x0, m, m0
    lib["configure"]()
    A, Q = Box(4).ln(), Box("2.5").ln()
    R, R0 = 1+Q/D("1.1"), 1+Q/D(".08")
    tau, H = root(Box("1.8")), h(Box(1))
    d = 2*tau
    assert d > "1.25" and D("1.2")*H < ".9"
    # Nine ordinary cells. Side taps after cell 2 and after cell 1
    # precede the triplet from cell 9 by seven and eight steps.
    def terminal(k):
        assert k*tau > "1.25"
        return root(D("1.5")+g*Box(".6").exp(), g*H*((1-k*tau)/2).exp())
    a, b = terminal(7), terminal(8)
    gap = b-a
    assert ".0059" < gap < ".006"
    G = g+D("1.2")*Box(".6").exp()
    x0 = D("1.2")*H*((1-3*tau)/2).exp()
    v, v0 = root(G), root(G,x0)
    m, m0 = 19*tau+v, 19*tau+v0
    assert ".182" < v0 < ".183" and ".367" < v < ".368"
    assert "12.847" < m0 < "12.849" and "13.0325" < m < "13.033"
    assert m0-D(".001") > R0 and m-D(".001")+D(".16")-tau > R0
    # Terminal and first hub each add one firing. The first test
    # follows the root, nine relays, terminal, hub and two more relays.
    t0 = 13*tau+a+v0
    print("Ordinary",show(tau),"tap",show(d),"recovery",show(R))
    print("Terminals",show(a),show(b),"initial lead",show(gap))
    print("First and regular gate latencies",show(v0),show(v))
    print("First test",show(t0),"main returns",show(m0),show(m))
    return gap,t0


def acquisition():
    """Reference flight times through lap 10 inclusive, from the raw laws.
    The two other rings use the same echo lags in the intact execution.
    """
    hub = Cell()
    t = Box(0)
    periods = []
    for n in range(12):
        if n:
            assert t > hub.open
        old = hub.g
        hub.g = old+D(".6")
        u = hub.read(t)
        hub.g = old
        assert u is not None and ".16" < u < ".667"
        if n:
            periods.append(t+u-last)
        last = t+u
        check = hub.read(last+d)
        assert u+d > "1.25" and check is None
        if n < 5:
            assert hub.lag > "1.25"
        else:
            assert hub.lag < "1.10"
        if n == 10:
            assert hub.b == D("1.1") and hub.g.lo == hub.g.hi == 4
        if n in (0,4,5,7,10):
            print(f"Echo {n:2}  lag {show(hub.lag)}  g {show(hub.g)}  b {hub.b}")
        t = last+(m if n else m0)
    # First lap has no tail. Other tails cannot exceed the cap case.
    assert periods[0]-tau > R0
    assert all(p-tau > R0 for p in periods)
    return periods


def transfer(width, first=False):
    """Bounds on phi'(s), hence on phi(s)/s. h' decreases here."""
    t,x = (v0,x0) if first else (v,Box(0))
    left = t-width
    assert left > ".04"
    low = G*slope(t)-x*(-left/2).exp()/2
    high = G*slope(left)-x*(-t/2).exp()/2
    p,q = g*slope(width),g*A
    assert 0 < low and 0 < p
    return Box((p/(high+p)).lo,(q/(low+q)).hi)


def chain(width):
    product = Box(1)
    for _ in range(4):
        b = transfer(width)
        product *= b
        width = Box((width*b).hi)
    return product


def controls():
    global period, fixed, dz, beta, rate
    wide = Box(".02")
    for first in (True,False):
        ratio = transfer(wide,first)
        assert ".12" < ratio < ".21"
        if not first:
            assert ratio > ".18"
    assert D(".21")**4*D(".02") < D(".00004")
    # All return roots. At any earlier echo the admitted part is bounded
    # by the saturated echo at d. At the start there is no tail at all.
    assert echo(d) < ".873"
    assert D(".9")*Box("-5.33").exp() < ".0044"
    assert (1+D("1.347")-D("13.032"))/2 < D("-5.33")
    assert D(".0044")+D("4.6")*h(Box(".16")) < ".9"
    assert D("4.6")*h(Box(".165")) > ".9"
    assert D("1.8")*A*(-A*D(".667")).exp()-D(".45") > ".53"
    assert 1+D(".0044")/D("1.06") < D("1.005")
    # At a first echo FIRE equality at expiry need not be decided.
    assert echo(d+D(".01266")) < ".9" < echo(d+D(".01267"))
    assert d-D(".013") > "1.32" and d+D(".013") < "1.347"
    assert D("1.32")+D(".16") > D("1.25")
    assert R-D("1.347") > ".48"
    # Echo at p is still silent. Bound the partial derivatives of Z.
    lo, hi = Box("1.32"), Box("1.347")
    e = Box(echo(lo).lo, D(".9"))
    z = Box("13.032","13.033")
    u = Box(".16",".165")
    p = Box(lo.lo,hi.hi)
    f = ((1+p-z-u)/2).exp()
    den = D("4.6")*A*(-A*u).exp()-D(".45")
    slope_p = A*(1+e)*f/den
    slope_z = 1+e*f/(2*den)
    assert ".0023" < slope_p < ".0026" and 1 < slope_z < "1.001"
    assert 1+2*D(".0023")-D("1.001")*D(".21")**4 > D("1.0026")
    assert D("1.0052")*D(".01267") < D(".013") and D(".013") + D(".006") < D(".02")
    assert D(".998") < 1-D("1.005")*D(".21")**4
    assert 1-D(".18")**4 < D(".999")
    assert D("1.347")+1+D("1.25") < tau+1+Box("2.5").ln()/D(".38")
    assert D("1.32") + D(".48") > 1+D(".04")+tau
    # Calibrated limiting rate of the intact run.
    residual = echo(d)*((1+d-m)/2).exp()
    fixed = root(Box("4.6"),residual)
    period = m+fixed
    den = D("4.6")*A*(-A*fixed).exp()-D(".45")
    dz = 1+residual*(-fixed/2).exp()/(2*den)
    beta = g*A/(G*slope(v)+g*A)
    rate = 1-dz*beta*beta*beta*beta
    assert ".998" < rate < ".999"
    print("Echo threshold offset in (.01266,.01267), -Z_p",bounds(slope_p))
    print("Period",show(period),"phi'(0)",show(beta),"lead ratio",show(rate))
    print("Laps per decimal place",show(Box(10).ln()/(-rate.ln())))
    print("Time per decimal place",show(period*Box(10).ln()/(-rate.ln())))
    for n in (4,8,16,32):
        factor = 1-dz*power(beta,n)
        assert 0 < factor < 1 and D("1.001")*D(".21")**n < D(".002")
        cost = Box(10).ln()/(-factor.ln())
        print(f"{n} gates per bank, {73+2*n} cells, limiting laps per decade",bounds(cost))


def guards():
    w = Box(".05")
    floor = D(".9")-(w/2).exp()*(D(".9")-D(".375")*h(w))
    assert floor > ".00264" and floor/(12*A) > ".000158"
    print("OFF quiet for .05, unexpired total gain >=1.5: deficit above .00264.")
    # Separate first-FIRE experiment. Even the best drive takes time
    # to get from the low to the high threshold, leakage included.
    assert 12*slope(Box(".1")) > ".45"
    assert 12*h(Box(".1")) > "1.35"
    lo,hi = Box(".001236760665"),Box(".001236760666")
    def high(t):
        return D(".89")*(-t/2).exp()+12*h(t)
    assert high(lo) < ".91" < high(hi)
    assert 1024*lo > "1.26644"
    print("First-FIRE guards, eta=.01, time per step in (.001236760665,.001236760666)")
    # A naive low-OFF/high-ON comparison can run backwards at a relay.
    # Initial q=.989, background on L+M, extra R in ON.
    def excess(gain,t):
        return D(".889")*(-t/2).exp()+D(gain)*h(t)
    assert excess("1.5",Box(".001")) > ".89"
    assert excess("1.8",Box(".001")) < ".91"
    print("Naive comparison at .001: low OFF has fired, high ON has not.")


def power(x,n):
    y = Box(1)
    while n:
        if n % 2:
            y *= x
        x *= x
        n //= 2
    return y


def table(gap,t0,periods):
    # During acquisition use a uniform bound on the flight derivative.
    # From lap 11 use the exact stationary echo and narrow that bound.
    t11 = t0+sum(periods)+v-v0
    print("Certified ranges. Columns are lap, prior FIREs, test date,")
    print("charge missing at gate 1, elapsed time to gate 4, gate 4 OFF shortfall.")
    n = 0
    for goal in (11,1000,10000,50000):
        while n < goal:
            count = 1 if n < 11 else min(goal-n,250)
            width = Box(gap.hi)
            if n == 0:
                b = transfer(width,True)
                frac = b*b*b*b
            else:
                frac = chain(width)
            slope_z = Box(1,"1.005")
            if n >= 11:
                # The crossing latency changes by at most .001 times
                # the main advance because 1 < Z_z < 1.001.
                change = Box(0,(width*frac).hi)
                u = fixed-D(".001")*change
                x = echo(d)*((1+d-m+change-u)/2).exp()
                slope_z = 1+x/(2*(D("4.6")*A*(-A*u).exp()-D(".45")))
            ratio = 1-slope_z*frac
            assert ".998" < ratio < 1
            gap *= power(ratio,count)
            n += count
        fraction = 1-chain(Box(gap.hi))
        assert 0 < fraction < 1
        elapsed = gap*fraction
        missing = gap*G*Box(slope(v).lo,slope(v-Box(gap.hi)).hi)
        prev = gap
        for _ in range(3):
            prev *= transfer(Box(prev.hi))
        last = prev*(1-transfer(Box(prev.hi)))
        shortfall = g*last*Box(slope(Box(last.hi)).lo,A.hi)
        assert 0 < elapsed and 0 < shortfall < missing
        print(n,21+69*n,show(t11+(n-11)*period),bounds(missing),bounds(elapsed),bounds(shortfall))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        initial, first = start()
        prefix = acquisition()
        controls()
        table(initial,first,prefix)
        guards()
