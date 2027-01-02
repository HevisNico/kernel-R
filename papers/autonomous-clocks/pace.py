"""Did the clock change or did the journey? Python 3.10+, standard library.

Analytic interval reduction for the specific immediate-wire circuits in
pace.tex. The launch site selects a rail. After preparation every triplet
except the first enters a recovered relay with fixed gains. No fitting,
preloaded reader states, programmed link delays or external resets.
"""
from decimal import Decimal as D, localcontext
from pathlib import Path
from runpy import run_path
from itertools import product

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, Cell, h, crossing = (lib[k] for k in ("Box", "Cell", "h", "crossing"))


def fmt(x):
    assert x.hi-x.lo < D("1e-10")
    return f"{(x.lo+x.hi)/2:.9f}"


def latency(gain, x=0):
    """Residual x at the beginning of a fully admitted batch."""
    assert x < D(".3") and gain > D("1.61")
    assert x+gain*h(Box(".04")) < ".9" and gain*A/4 > ".45"
    return crossing(lambda t: x*(-t/2).exp()+gain*h(t), D(".04"), D(1))


def warm():
    # The rail taps at 0, 6, 12 deliver both sides, both sides, middle.
    # x stores excess at the last expiry. The next x0 bounds the entire
    # tail during the new exposure. A full silence writes log-gain .6.
    gains = [Box(".3"), Box("1.2"), Box(".3")]
    x = Box(0)
    assert 6*tau > "1.25"
    for ports in [(0, 2), (0, 2), (1,)]:
        x0 = x*((1-6*tau)/2).exp()
        new = sum(gains[k] for k in ports)*H
        assert x0+new < ".9"
        x = x0*Box("-.5").exp()+new
        for k in ports:
            gains[k] = gains[k]*Box(".6").exp()
            assert gains[k] < 4
    return sum(gains), x


def station(clock, line):
    """Tap period and the two return latencies from a chosen launch rail."""
    g, tail = warm()
    first = latency(g, tail*((1-6*tau)/2).exp()) if clock else tau
    p = 20*tau+(fast if clock else tau)
    # Enter the learned last route cell after the tap and 17 relays.
    v = latency(g, tail*((1-6*tau-first-17*tau)/2).exp()) if line else tau
    d0 = 17*tau+v
    d = 17*tau+(fast if line else tau)
    assert d0 > d-D(".001") and d0 < d+D(".001")
    assert p-tau > R0 and 20*tau > R0 and p-v > R0
    assert p > "13.51" and 11 < d < 12
    return first, p, d0, d


def tags(p, d0, d, branch):
    """Time zero is the first tap. Passive branches can run separately."""
    t = Box(0)
    route = d0
    while True:
        if branch == "clock":
            yield t, t+18*tau
        elif branch == "path":
            yield t+15*tau, t+route
        else:
            assert branch == "joint"
            yield t, t+route
        t = t+p
        route = d


def run(dates, expected, long_first, exceptional=False):
    """Only the observer checks words and rates. Cell.read sees a date."""
    reader, witness = Cell(), Cell()
    words = []
    b12 = None
    for i in range(15):
        pair = next(dates)
        word = ""
        for j, t in enumerate(pair):
            u = reader.read(t)
            word += "0" if u is None else "1"
            if u is not None:
                response = witness.read(t+u)
                if i >= 12 and "0" in expected:
                    assert response is not None
            if i >= 12 and j == int(long_first):
                # The pulse after the LONG inter-input gap.
                assert reader.lag.hi == 0 and ".193" < u < ".195"
        words.append(word)
        if i >= 12:
            assert word == expected and reader.g.lo == reader.g.hi == 4
            assert reader.b == (D(".78") if exceptional else D("1.1"))
            if b12 is None:
                b12 = witness.b
            if "0" in expected:
                assert witness.b <= D(".18") and witness.g > "2.18"
                assert witness.open is not None and witness.left.hi == 0
            else:
                assert witness.b >= D(".68")
    return " ".join(words[:13]), b12


def experiments():
    for clock, line in product((0, 1), repeat=2):
        first, p, d0, d = station(clock, line)
        print(f"Launch {clock}{line}   first tap latency {fmt(first)}   period {fmt(p)}"
              f"   first return {fmt(d0)}   later {fmt(d)}")
        print("P-D", fmt(p-d), " D/P", fmt(d/p))
        for branch in ("joint", "clock", "path"):
            early = branch == "path"
            single = {"clock":clock, "path":line, "joint":clock and not line}[branch]
            expected = ("10" if early else "01") if single else "11"
            exceptional = branch == "joint" and line and not clock
            log, b = run(tags(p, d0, d, branch), expected, not early, exceptional)
            print(f"  {branch:5} {log}   witness b {b}")
            if branch != "joint":
                assert (b <= D(".18")) == bool(single)
    print("A remote copy of the clock reader receives the same dates shifted by 9 tau.")


def continuation():
    # Long gaps > 11.5. After a possible miss, the residual at the new
    # pulse is bounded by the previous peak times free decay.
    r = 1+Q/D("1.1")
    x = D(".9")*Box("-5.25").exp()
    assert x < ".00473" and x+4*h(Box(".193")) < ".9" < 4*h(Box(".195"))
    # Translate the lag bands to full protected/reopened decisions.
    def tail(z):
        return 4*(-A*z).exp()*h(1-z)
    lag = r+Box(".193", ".195")-(2*tau+fast)
    assert ".507" < lag < ".511" and tail(lag) < ".9"
    z = r+Box(".193", ".195")-3*tau
    assert ".026" < z < ".029" and tail(z) > ".9"
    assert 1+Q/D(".78")+D(".195") < 4*tau-fast
    assert 17*tau+fast > "11.5"
    assert 20*tau+fast-3*tau > "11.5"
    assert 21*tau-(4*tau-fast) > "11.5"
    # Once one response per lap persists the witness can follow forever.
    assert 20*tau+fast-D(".002") > R0+1
    print("Capped reader lag, short", lag.report(), "ordinary", z.report())


def ambiguous():
    # One weak side pulse in a clock OR one in a link. The shortened
    # period and the shortened second flight use precisely the same gain.
    side = D(".3")*Box(".6").exp()
    us = latency(D("1.5")+side)
    P = 21*tau
    delta = tau-us
    assert P-delta-tau > R0
    # Matched first tick: two four-stage blocks. The last stage of
    # exactly one block gets an early weak side contact.
    side_first = latency(D("1.5")+side, D(".3")*H*((1-3*tau)/2).exp())
    assert D(".3")*H < ".9" and 3*tau > "1.25"
    # Special terminal, one earlier middle pulse and then a triplet.
    assert D("1.2")*H < ".9"
    m = D("1.2")*Box(".6").exp()
    x = D("1.2")*H*((1-3*tau)/2).exp()
    assert x+(m+D(".6"))*h(Box(".04")) < ".9"
    w = crossing(lambda u: x*(-u/2).exp()+(m+D(".6"))*h(u), D(".04"), D(1))
    # A pulse from the clone of the first tap arrives after 16 relays
    # and the special terminal. The ordinary link has already fired.
    d = 15*tau+w
    M = Box("1.25").ln()/D(".02")
    mu = D(".02")+1/M-D(".02")/((M*D(".02")).exp()-1)
    z = (Q-D(".08")*(d-1)+D(".1")*mu)/D(".18")
    assert d < R0 and 1 < z < "1.10" and d+D("1.25") < P-delta-tau
    assert P-delta-tau > d+z
    print("Two launch blocks", fmt(7*tau+side_first), "side delay", fmt(us),
          "shortening", fmt(delta))
    print("Special terminal", fmt(w), "silent lag", fmt(z))
    print("First gap in both examples", fmt(P-delta))

    def pair_delay(gap):
        assert gap > "1.25"
        return latency(m, D("1.2")*H*((1-gap)/2).exp())

    for quick, drift in product((False, True), repeat=2):
        period = P-delta if quick else P
        b1 = period-delta if drift else period
        b2 = b1+period
        if not drift:
            assert b1-tau > R0
        # First two pulses of M, then its first two outputs into N.
        l1 = b1+pair_delay(b1)
        assert b2-l1 > R0
        l2 = b2+latency(m)
        r = l2+pair_delay(l2-l1)
        # One-shot start copy launches 27 relays, special, writer.
        arm = 28*tau+w
        span = r-arm
        lag = (Q-D(".08")*(span-1)+D(".1")*mu)/D(".18")
        assert 1 < span < R0 and 1 < lag < 3*tau
        if lag > "1.25":
            gain = Box("1.2")
        elif lag < "1.10":
            gain = m
        else:
            assert "1.10" < lag < "1.25"
            gain = D("1.2")*(D(".8")*((-A*(lag-D("1.10"))/D(".15")).exp()-D(".25"))).exp()
        # L gets an initial silent middle input from W, then a possible
        # second one. The one-time side probe is the only use of LEFT.
        probe, left = r+3*tau, 50*tau
        assert left+D("1.25") < b2+period
        if quick:
            assert gain*H < ".9"
            assert left-arm > 10
            assert D("1.2")*H*((1-left+arm)/2).exp()+D(".3")*H < ".9"
            result = "raised"
        else:
            assert gain*H > ".9"
            hit = probe+latency(gain)
            latch = hit+pair_delay(hit-arm)
            assert latch+D("1.25") < left < latch+R0-D("1.25")
            result = "unchanged"
        print(f"Clock {int(quick)} link {int(drift)}  b1 {fmt(b1)} b2 {fmt(b2)}"
              f"  span {fmt(span)} gain {fmt(gain)} left {result}")


def main():
    global A, Q, tau, H, R0, fast
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        lib["configure"]()
        A, Q = Box(4).ln(), Box("2.5").ln()
        H, R0 = h(Box(1)), 1+Q/D(".08")
        tau = latency(Box("1.8"))
        fast = latency(warm()[0])
        print("Ordinary", fmt(tau), "prepared", fmt(fast))
        continuation()
        ambiguous()
        experiments()


if __name__ == "__main__":
    main()
