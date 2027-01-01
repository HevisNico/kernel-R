"""An independent interval check of a third cell reading the second.

Python 3.10+ standard library. No import of the floating-point pulse solver.
Uses the documented correctly rounded Decimal.exp and Decimal.ln, and
outward neighbours for arithmetic. All strict comparisons are mandatory.
Only the event regimes used here are supported. Any ambiguous ordering or
uncovered partial dose aborts. This is a numerical certificate, not Lean.
"""
from decimal import Decimal as D, localcontext


class Box:
    def __init__(self, lo, hi=None):
        self.lo = D(lo)
        self.hi = self.lo if hi is None else D(hi)
        assert self.lo <= self.hi

    def __neg__(self):
        return Box(self.hi.copy_negate(), self.lo.copy_negate())

    def __add__(self, other):
        y = box(other)
        return outer(self.lo+y.lo, self.hi+y.hi)

    __radd__ = __add__

    def __sub__(self, other):
        return self + (-box(other))

    def __rsub__(self, other):
        return box(other) + (-self)

    def __mul__(self, other):
        y = box(other)
        p = [a*b for a in (self.lo, self.hi) for b in (y.lo, y.hi)]
        return outer(min(p), max(p))

    __rmul__ = __mul__

    def __truediv__(self, other):
        y = box(other)
        assert y.lo > 0
        return self * outer(1/y.hi, 1/y.lo)

    def __rtruediv__(self, other):
        return box(other) / self

    def __lt__(self, other):
        return self.hi < box(other).lo

    def __gt__(self, other):
        return box(other) < self

    def exp(self):
        return outer(self.lo.exp(), self.hi.exp())

    def ln(self):
        return outer(self.lo.ln(), self.hi.ln())

    def report(self):
        return f"[{self.lo:.9f}, {self.hi:.9f}]"  # rounded display only


def outer(lo, hi):
    return Box(lo.next_minus(), hi.next_plus())


def box(x):
    return x if isinstance(x, Box) else Box(x)


A, Q, M = None, None, None


def h(t):
    return A/(A-D(".5"))*((-t/2).exp()-(-A*t).exp())


def crossing(fn, lo, hi):
    """Bracket a monotone crossing. An ambiguous central sign is not a root."""
    assert fn(Box(lo)) < ".9" and fn(Box(hi)) > ".9"
    for _ in range(150):
        mid = (lo+hi)/2
        y = fn(Box(mid))
        if y < ".9":
            lo = mid
        elif y > ".9":
            hi = mid
        else:
            break
    assert hi-lo < D("1e-14")
    assert fn(Box(lo)) < ".9" and fn(Box(hi)) > ".9"
    return Box(lo, hi)


class Cell:
    def __init__(self):
        self.b = D(".08")
        self.g = Box("1.2")
        self.open = self.last = self.fire = None
        self.left = Box(0)

    def _mark(self, t):
        """Reopening after a MARK starting strictly under protection."""
        b = self.b
        lag = self.open-t
        assert lag > ".02"
        if lag < ".04":
            # The entire received part is in SLOW and below saturation.
            assert self.fire+1 < t+D(".02") and b < 1
            def integrated(u):
                return b*(u+D(".02")-lag)+(u+((-M*u).exp()-1)/M)/2
            lo, hi = D(0), D(".02")
            for _ in range(150):
                mid = (lo+hi)/2
                y = integrated(Box(mid))
                if y < 0:
                    lo = mid
                elif y > 0:
                    hi = mid
                else:
                    break
            assert hi-lo < D("1e-14")
            assert integrated(Box(lo)) < 0 < integrated(Box(hi))
            u = Box(lo, hi)
            self.open = t+D(".02")+u
            self.b = b+(1-(-M*u).exp())/2
            return
        assert lag > ".04"
        if b > 1:
            c, new = D("1.1")-b, D("1.1")
        else:
            assert b < 1
            c, new = D(".1"), b+D(".1")
        width = -(1-2*box(c)).ln()/M
        mu = Box(".02")+1/M-width/((M*width).exp()-1)
        if self.fire+1 < t+D(".02"):
            self.open = (self.open*b+(t+mu)*c)/new
        else:
            assert self.fire+1 > t+D(".04")
            self.open = self.fire+1+Q/new
        assert self.open-t > ".04"
        self.b = new

    def read(self, t):
        """One middle-port pulse. All times local to the same experiment."""
        if self.last is not None:
            assert t-self.last > "1.25"
        g, b = self.g, self.b
        x = self.left if self.last is None else self.left*(-(t-self.last-1)/2).exp()
        self.last = t
        # The scheduled reopening moves when a MARK occurs before it.
        if self.open is None or self.open < t:
            z = Box(0)
        else:
            assert self.open > t and x < "1e-35"
            if b != D("1.1") and not self.open-t < ".02":
                self._mark(t)
            z = self.open-t
        self.lag = z
        if z > 1:
            end = Box(0)
        else:
            assert z < 1
            def charge(u):
                return x*(-u/2).exp()+g*(-A*z).exp()*h(u-z)
            end = charge(Box(1))
            # The derivative times exp(u/2) decreases on the active interval.
            # For silence we require positive derivative at expiry. For a hit
            # it suffices to have positive derivative whenever charge is .9.
            assert g*A/4 > end/2 or (end > ".9" and g*A/4 > ".45")
            assert x < ".9"
            if end > ".9":
                latency = crossing(charge, max(D(".04"), z.hi), D(1))
                self.fire = t+latency
                self.open = self.fire+1+Q/self.b
                assert self.open-t > "1.25"
                self.left = Box(0)
                return latency
        assert end < ".9"
        self.left = end
        if z < "1.10":
            dose = Box(".6")
        elif z > "1.25":
            return None
        else:
            # Reopen strictly inside ERROR. Integrate its READY suffix.
            assert z > "1.10" and z < "1.25"
            dose = D(".8")*((-A*(z-D("1.10"))/D(".15")).exp()-D(".25"))
        gain = g*dose.exp()
        assert gain < 4 or gain > 4
        self.g = gain if gain < 4 else Box(4)
        return None


def trial(omit):
    clock, witness = Cell(), Cell()
    events, read, late = [], [], {}
    for i in range(61):
        if i == omit:
            continue
        t = Box(D("1.28")*i)  # translate the first incoming pulse to zero
        u = clock.read(t)
        if u is None:
            continue
        events.append(i)
        v = witness.read(t+u+1)
        if v is not None:
            read.append(i)
        late[i] = (u, witness.lag, v, witness.b)
    assert events[:3] == [1, 5, 7]
    assert [i for i in events if i <= 38] == [1, 5, 7]+list(range(10, 40, 2))
    suffix = list(range(41 if omit == 40 else 40, 61, 2))
    assert events[18:] == suffix
    assert read == [5, 12, 16, 20, 22]+list(range(26, 40, 2))+suffix
    assert clock.b == D("1.1") and clock.g.lo == clock.g.hi == 4
    assert witness.g.lo == witness.g.hi == 4
    expected = D(".78" if omit == 41 else ".68")
    assert witness.b == expected
    assert late[38][3] == D(".68")
    if omit == 41:
        u, z, v, b = late[44]
        assert ".05668" < z < ".05670" and b == D(".78")
        assert ".27132" < v < ".27135"
        assert ".19479" < late[42][0] < ".19480"
        assert ".11640" < u < ".11642"
        print("Omit 41, relay reopening lag at 44 (rounded)", z.report())
    if omit == 40:
        assert all(late[i][1] < ".02" for i in (43, 45, 47))
    # A narrow invariant interval for continuation under the uniform drive.
    u, z, v, _ = late[events[-1]]
    assert ".0752" < u < ".0754" and z < ".00001"
    assert ".19479" < v < ".19480"
    # Diagnostic branch only. Stop after slot 60. No further arrivals on
    # either cell until both have reopened. Probe the relay in isolation.
    assert clock.open < 100 and witness.open < 100
    a = witness.read(Box(100))
    assert ".19479" < a < ".19480"
    second = witness.read(Box("101.9"))
    assert (second is not None) == (omit == 41)
    print(f"Omit {str(omit):4}  relay b before probe {expected:.2f}"
          f"  second FIRE {second is not None}")


def continuation():
    # Bound the saturated return on [.0752,.0754] by monotonicity.
    for u in (Box(".0752"), Box(".0754")):
        z = 1+Q/D("1.1")+u-D("1.28")
        r = 4*(-A*z).exp()*h(1-z)*Box("-.14").exp()
        def f(v):
            return r*(-v/2).exp()+4*h(v)
        assert f(Box(".0752")) < ".9" < f(Box(".0754"))
    assert Box(".19480")+1+Q/D(".68") < "2.5598"
    print("Uniform continuation box [.0752,.0754] verified.")


def readout():
    latency = crossing(lambda u: 4*h(u), D(".04"), D(".25"))
    mu = Box(".02")+1/M-Box(".02")/((M*D(".02")).exp()-1)
    def tail(z):
        return 4*(-A*z).exp()*h(1-z)
    z = Box(".48718487244", ".48718487246")
    assert tail(Box(z.lo)) > ".9" > tail(Box(z.hi))
    for b, l, r in ((D(".68"), "1.98780", "1.98782"),
                    (D(".78"), "1.82367", "1.82369")):
        gap = latency+1+(Q+mu*D(".1")-z*(b+D(".1")))/b
        assert l < gap < r
        for d in (D("1.82367"), D("1.98782")):
            lag = (Q-b*(d-latency-1)+mu*D(".1"))/(b+D(".1"))
            assert ".04" < lag < 1 and d-latency > 1
        print(f"Critical diagnostic gap for b={b} lies in ({l},{r})")


def configure():
    """Initialize model constants under the caller's decimal precision."""
    global A, Q, M
    A = Box(4).ln()
    Q = Box("2.5").ln()
    M = Box("1.25").ln()/D(".02")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        configure()
        for omitted in (None, 40, 41):
            trial(omitted)
        continuation()
        readout()


if __name__ == "__main__":
    main()
