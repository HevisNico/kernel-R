"""Bounds for the reciprocal exchange and the four local outputs.

Standard library Python 3.10+, with assertions enabled. Uses the Decimal
interval arithmetic of trace.py. Bisection proposes endpoints only. Direct
strict comparisons certify them. No branch reads a nominal simulation log.
"""
from decimal import Decimal as D, localcontext, ROUND_FLOOR, ROUND_CEILING
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, h = lib["Box"], lib["h"]


def bracket(x):
    def endpoint(u, direction):
        return u.quantize(D(".000001"), rounding=direction)
    return f"[{endpoint(x.lo, ROUND_FLOOR)},{endpoint(x.hi, ROUND_CEILING)}]"


def cross(fn):
    """Enclose all upward roots of an increasing family, at scalar ages."""
    def bound(upper):
        a, b = D(".041"), D("1")
        for _ in range(65):
            t = (a+b)/2
            y = fn(Box(t))
            if (y.lo if upper else y.hi) < D(".9"):
                a = t
            else:
                b = t
        return b if upper else a
    lo, hi = bound(False), bound(True)
    assert fn(Box(".041")) < ".9" and fn(Box(1)) > ".9"
    assert fn(Box(lo)) < ".9" < fn(Box(hi))
    return Box(lo, hi)


class Bounds:
    def __init__(self, eps, tol):
        self.a = a = Box(4).ln()
        self.q = Box("2.5").ln()
        self.eps = qerr = Box(-eps, eps)
        self.factor = f = qerr.exp()
        rates = Box(1-tol, 1+tol)
        self.b = qerr+D(".08")
        self.err_rate = a/D(".15")*rates
        self.H = H = h(Box(1))
        self.hp = hp = a/(a-D(".5"))*(a/4-D(".5")*Box("-.5").exp())
        assert hp > 0 and a*a/4 > ".25"  # h increasing and concave on [0,1]
        tau = self.tau = cross(lambda t: qerr+D("1.8")*f*h(t))
        assert ".6665" < tau < ".66665"
        assert D("1.8")*f*hp > eps/2
        # The same bounds cover a sensor at rest after previous use.
        m = D(".975")/h(Box(".02"))*rates
        assert qerr+m*h(Box(".0199")) < ".975" < qerr+m*h(Box(".0201"))
        assert m*hp > eps/2
        start = Box(".0199", ".0201")
        assert start+D(".02")/rates < ".041"
        self.err_start = start+D("1.08")/rates
        self.err_end = start+D("1.23")/rates
        assert self.err_start > "1.096" and self.err_end < "1.254" < 2*tau
        mark_rate = Box("1.25").ln()/D(".02")
        self.mu = start+(1/mark_rate-D(".02")/D(".25"))/rates
        self.cap_min = 4*(1-tol)
        assert Qmin(self.q) > "1.254"
        assert qerr+D("1.2")*f*H < ".9"  # first pulse at each flag
        assert D("1.2")*f*Box(".6").exp()*H+qerr > ".9"
        assert D("1.2")*f*Box(".6").exp() < self.cap_min
        assert D(".6")*f*H+qerr < ".9"  # even overlapping weak pulses
        work = (3*4*rates+3*m+1)*a+D("1.1")
        work += D("4.5")*mark_rate*rates+D("2.4")*self.err_rate
        assert work < 500

    def link(self, k):
        t = self.tau
        h0 = D(".3")*self.factor*self.H
        x = self.eps+h0*(((1-6*t)/2).exp()+((1-k*t)/2).exp())
        g = self.factor*(D("1.2")+D(".3")*Box(".6").exp())
        assert 3*t > self.err_end
        assert g*self.hp > x/2  # monotonic throughout simultaneous pair
        u = cross(lambda r: x*(-r/2).exp()+g*h(r))
        return 6*t+u

    def read(self, span):
        assert span > 1 and span < 1+self.q/self.b
        lag = (self.q-self.b*(span-1)+D(".1")*self.mu)/(self.b+D(".1"))
        assert self.err_start < lag < self.err_end
        dose = D(".8")*((-self.err_rate*(lag-self.err_start)).exp()-D(".25"))
        g = D("1.2")*self.factor*dose.exp()
        assert g < self.cap_min
        # The helper if present arrives at least four relay latencies
        # after the return. Each probe is a separate, initially armed copy.
        assert 4*self.tau > self.err_end
        assert D(".6")*self.factor+g < self.cap_min
        signals = []
        for j in (None, 0, 2, 5):
            support = D(".3")*self.factor
            residual = Box(0)
            active = g
            if j is None:
                active = g+2*support
            elif j == 0:
                active = g+support
            else:
                assert j*self.tau > self.err_end
                residual = support*self.H*((1-j*self.tau)/2).exp()
            assert active*self.hp > residual/2
            assert active*h(Box(".041"))+residual < ".9"
            end = active*self.H+residual*Box("-.5").exp()
            assert end < ".9" or end > ".9", (j, bracket(end))
            signals.append("1" if end > ".9" else "0")
        return g, "".join(signals)


def Qmin(q):
    return 1+q/D("1.1")


def tests(eps, tol):
    env = Bounds(eps, tol)
    t = env.tau
    print("Charge / log-gain / b radius", eps, "    port parameter radius", tol)
    print("Relay", bracket(t))
    lengths = {k: env.link(k) for k in range(3, 7)}
    previous = None
    for k, length in lengths.items():
        # Sender and witness latencies can differ. The two legs and the
        # turnaround can have independent fabrication and birth offsets.
        d = 2*length+2*t-t
        g, out = env.read(d)
        assert out == "1"*(k-2)+"0"*(6-k)
        assert previous is None or previous < g
        print("Pair", k, bracket(d), bracket(g), out)
        previous = g
    x, y = lengths[3], lengths[5]
    assert env.read(x+y+2*t-t)[1] == "1100"
    for m, target in ((0, "1000"), (1, "1100"), (2, "1110")):
        d = (2-m)*x+m*y+lengths[4]+2*t-(lengths[4]+t)
        g, out = env.read(d)
        assert out == target
        print("Triangle", m, bracket(d), bracket(g), out)
    for m, target in ((0, "1000"), (2, "1100"), (4, "1111")):
        d = (4-m)*x+m*y+2*t-(x+y+t)
        g, out = env.read(d)
        assert out == target
        print("Loop", m, bracket(d), bracket(g), out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        lib["configure"]()
        tests(D("0"), D("0"))
        tests(D(".00001"), D(".003"))
