"""A nominal raw FIRE divider. One launch, two cells, fixed delayed fan-out.

Python 3.10+, standard library. The source operates the way oscillator.py
does when every return arrives after spontaneous reopening. Its feedback
has three destinations on the source. Eleven other delayed deliveries from
each FIRE go to the same middle port of a second, initially nominal cell.
The taps are a supplied timing structure. No parity or counter feeds back.

The receiver uses the exact piecewise charge and dose equations, with
floating-point evaluation and bisection. The reduced solver checks its
regime at each step. This is not a general hybrid simulator or Lean proof.
"""
from itertools import islice
from math import exp, expm1, log, log1p, inf
from typing import NamedTuple

A, Q = log(4), log(2.5)
M, E = log(1.25)/.02, log(4)/.15
CAP = 1.1
T = 1.28


def h(t):
    return A/(A-.5)*(exp(-t/2)-exp(-A*t))


def cross(fn, a, b):
    assert fn(a) <= 0 <= fn(b)
    for _ in range(60):
        x = (a+b)/2
        if fn(x) < 0:
            a = x
        else:
            b = x
    return b


SEED = cross(lambda t: 1.8*h(t)-.9, .5, 1.)


def source(spacing, taps=11):
    """Relative delivery dates from the fixed source router, in time order."""
    delay = taps*spacing-SEED
    wires = tuple(1+j*spacing for j in range(taps))
    # Each simultaneous three-port batch starts from rest and fires before
    # ERROR. Neither the MARK nor the ERROR sections change a parameter.
    assert delay > 1+Q/.08 and spacing > 1.25
    assert wires[-1] < delay+SEED+wires[0]
    fire = SEED
    while True:
        for wire in wires:
            yield fire+wire
        fire += delay+SEED


def mark_integrals(b, learn):
    """Projected MARK increment and its time integral while protected."""
    room = CAP-b
    stop = .02 if room >= .1 else -log1p(-2*room)/M

    def values(t):
        u = max(0., t-.02)
        if not learn or u == 0:
            return 0., 0.
        l = min(stop, u)
        amount = -.5*expm1(-M*l)
        return amount, .5*(l+expm1(-M*l)/M)+(u-l)*amount
    return values


class Reading(NamedTuple):
    arrival: float
    reopen: float
    latency: float | None
    gain: float
    rate: float


def receiver(dates, mark=True, error=True):
    """One raw input per arrival. State is at the next arrival after each step.

    fast = time left in FAST. debt = log drop still required in SLOW
    (the full drop during FAST). extra = charge above rest when READY.
    An infinite reopen entry means still closed at the next arrival.
    """
    b, g = .08, 1.2
    fast = debt = extra = 0.
    arrival = next(dates)
    for following in dates:
        gap = following-arrival
        assert gap > 1.25  # sensor returns to rest after each raw pulse
        dose = mark_integrals(b, mark)
        start = dose(fast)[1]

        def drop(t):
            return b*max(0., t-fast)+dose(max(t, fast))[1]-start

        spent = drop(gap)
        if not debt:
            z = 0.
        elif spent < debt:
            z = inf
        else:
            z = cross(lambda t: drop(t)-debt, fast, gap)
        b = min(CAP, b+dose(min(z, .04))[0])

        def charge(t):
            tail = g*exp(-A*z)*h(t-z) if t >= z else 0.
            return extra*exp(-t/2)+tail

        # A difference of exponentials has at most one maximum here.
        # For a silent read check that no earlier peak was missed.
        end = charge(1.)
        assert end >= .9 or z >= 1 or g*A*exp(-A) > end/2
        assert extra < .9 and g*A*exp(-A*.04) > .45
        assert charge(.04) < .9  # no FIRE before the MARK window ends
        latency = None
        if end >= .9:
            latency = cross(lambda t: charge(t)-.9, max(.04, z), 1.)
            fast = max(0., latency+1-gap)
            debt = max(0., Q-b*max(0., gap-latency-1))
            assert latency+1+Q/CAP > 1.25  # ERROR is protected even after an omission
            extra = 0.
        else:
            extra = end*exp(-.5*(gap-1))
            fast, debt = 0., max(0., debt-spent)
            if error and z < 1.25:
                # Integrate only the READY suffix of the ERROR window.
                gain_dose = .8*(exp(-E*max(0., z-1.10))-.25)
                g = min(4., g*exp(gain_dose))
        yield Reading(arrival, z, latency, g, b)
        arrival = following


def contraction():
    """Uniform estimates on the post-cap return map for T=1.28."""
    z0 = 1+Q/CAP-T
    assert .55 < z0 < z0+.25 < 1
    tail = 4*exp(-A*z0)*h(1-z0)
    res = tail*exp(-(T-1)/2)
    assert tail < .761 and res < .662
    assert res*exp(-.04/2)+4*h(.04) < .9 < 4*h(.25)
    # h' decreases here. Differentiate the implicit crossing equation.
    hp = A/(A-.5)*(A*exp(-A*.25)-.5*exp(-.25/2))
    bound = 4*A*exp(-T/2-(A-.5)*z0)/(4*hp-res/2)
    assert bound < .589

    def latency(t):
        z = z0+t
        residual = 4*exp(-A*z)*h(1-z)*exp(-(T-1)/2)
        return cross(lambda u: residual*exp(-u/2)+4*h(u)-.9, .04, .25)

    fixed = cross(lambda t: t-latency(t), .04, .25)
    return latency, fixed, bound


def band():
    """Bounds from birth for arbitrary gaps between L and H, inclusive."""
    low, high = 1.27, 1.29
    mu = .02 + 1/M - .02/expm1(.02*M)
    assert 1.2*h(1) < .9
    g1 = 1.2*exp(.6)
    assert 3.98 < g1*exp(.6) < 4.
    def second(t, gap):
        return 1.2*h(1)*exp(-(gap-1+t)/2) + g1*h(t)
    assert second(.13, low) < .9 < second(.14, high)
    assert low > 1+.14
    def lag4(t, gap):
        return (Q-.08*(3*gap-1-t)-.1*(3*gap-3*mu))/.38
    assert .839 < lag4(.13, high) < lag4(.14, low) < .871
    assert 4*exp(-A*.839)*h(1-.839) < .9
    print("From birth, second latency in (.13,.14), fifth reopening lag in (.839,.871)")
    r = 1+Q/CAP
    assert high+.04 < r and r+1-2*low < .293
    lag = r-high
    peak = 4*exp(-A*lag)*h(1-lag)
    res = peak*exp(-(low-1)/2)
    assert peak < .782 and res < .683
    assert 3.98*exp(-A*.293)*h(.69-.293) > .9
    assert r+.69 < 2*low
    assert res*exp(-.04/2)+4*h(.04) < .9 < 3.98*h(.25)
    assert r+.25-low < 1.1 and 3.98*exp(.6) > 4
    hp = A/(A-.5)*(A*exp(-A*.25)-.5*exp(-.25/2))
    bound = 4*A*exp(-low/2-(A-.5)*lag)/(4*hp-res/2)
    assert bound < .600
    print(f"Gap band [{low},{high}]  skipped peak <= {peak:.7f} (rounded)"
          f"  derivative bound {bound:.8f}")


def perturb():
    """The observer deletes one delivery once. The receiver has no index."""
    for missing in (40, 41):
        def dates():
            for i, t in enumerate(source(T)):
                if i != missing:
                    yield t
        trace = list(islice(receiver(dates()), 129))
        fired = [i+(i >= missing) for i, row in enumerate(trace)
                 if row.latency is not None]
        assert [k for k in fired if 30 <= k < missing] == list(range(30, missing, 2))
        assert [k for k in fired if k > missing] == list(range(missing+1, 130, 2))
        assert all(r.rate == CAP and r.gain == 4 for r in trace[30:])
        print("Omit", missing, "  FIRE indices around omission",
              [j for j in fired if 36 <= j <= 48])
    # Three fixed, unequal tapped patterns and an additional stress test.
    from random import Random
    rng = Random(221)
    for k in range(131):
        def dates():
            t = SEED+1
            pat = [1.27, 1.29]*5+[1.28]
            for i in range(129):
                yield t
                t += pat[(i+k)%11] if k < 3 else rng.uniform(1.27, 1.29)
        trace = list(receiver(dates()))
        assert all(r.gain == 4 and r.rate == CAP for r in trace[40:])
        assert all((u.latency is None) != (v.latency is None)
                   for u, v in zip(trace[40:], trace[41:]))
    print("3 unequal periodic and 128 seeded nonperiodic test sequences passed.")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    work = (3*4+3*.975/h(.02)+1)*A+1.1+4.5*M+2.4*E
    assert work < 500  # per cell, invariant reserve [50,100]
    print(f"Nominal per-cell work bound {work:.6f}")
    print(f"Launch latency {SEED:.9f}   feedback {11*T-SEED:.9f}")
    print(f"Source period {11*T:.6f}   11 fixed taps   input spacing {T:.6f}")
    rows = list(islice(receiver(source(T)), 11*32))
    print("Index   reopen   latency    gain         b   (inf = still closed)")
    for i, row in enumerate(rows[:21]):
        lag = "-" if row.latency is None else f"{row.latency:.6f}"
        print(f"{i:5} {row.reopen:9.6f} {lag:>9} {row.gain:9.6f} {row.rate:6.3f}")
    hits = [i for i, row in enumerate(rows) if row.latency is not None]
    assert hits == [1, 5, 7]+list(range(10, len(rows), 2))
    assert rows[9].gain == 4 and rows[17].rate == CAP
    transfer, fixed, bound = contraction()
    assert .04 < rows[18].latency < .25
    for i in range(18, len(rows)-2, 2):
        assert abs(transfer(rows[i].latency)-rows[i+2].latency) < 1e-11
    dates = [rows[i].arrival+rows[i].latency for i in hits]
    assert max(abs(v-u-2*T) for u, v in zip(dates[-30:], dates[-29:])) < 1e-10
    blocks = [sum(i//11 == j for i in hits) for j in range(2, 10)]
    assert blocks == [6, 5]*4
    print("FIRE counts per group of 11 inputs from group 2", *blocks)
    print(f"Derivative bound {bound:.9f}   limiting latency {fixed:.12f}")
    print(f"Limiting raw FIRE spacing {2*T:.6f}   11 output cycles in two source periods")
    band()
    perturb()
    for mark, error, expected in ((False, True, 10), (True, False, 3), (False, False, 11)):
        trace = islice(receiver(source(T), mark, error), 440)
        idx = [i for i, row in enumerate(trace) if row.latency is not None]
        assert all(y-x == expected for x, y in zip(idx[-21:], idx[-20:]))
        print(f"MARK {int(mark)} ERROR {int(error)}   last 20 gaps in input slots: {expected}")
    for step in (1.27, 1.29):
        trace = islice(receiver(source(step)), 440)
        idx = [i for i, row in enumerate(trace) if row.latency is not None]
        assert all(y-x == 2 for x, y in zip(idx[-21:], idx[-20:]))
        print(f"Spacing {step:.2f}   last 20 gaps in input slots: 2")


if __name__ == "__main__":
    main()
