"""Interval proof checks for again.tex. Python 3.10+ and local trace.py.

Work from one reader firing to the next. The relays have only one source
each. They can be evaluated in causal order even when two trips overlap.
All branch choices below require strict interval signs unless certified
by wiring or an exact cap. No floating-point dates enter the proof.
"""
from decimal import Decimal as D, localcontext, ROUND_CEILING, ROUND_FLOOR
from functools import lru_cache
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("trace.py")))
B,h = lib["Box"],lib["h"]
Z,cap,bmax = B(0),B(4),D("1.1")
nominal = (B(".3"),B("1.2"),B(".3"))


def fmt(x,places=8):
    unit = D(1).scaleb(-places)
    l = x.lo.quantize(unit,rounding=ROUND_FLOOR)
    r = x.hi.quantize(unit,rounding=ROUND_CEILING)
    return f"[{l:.{places}f}, {r:.{places}f}]"


def setup():
    global a,Q,M,R,tau,P,d,J,K,s,u,e2,e3
    lib["configure"]()
    a,Q,M = B(4).ln(),B("2.5").ln(),B("1.25").ln()/D(".02")
    R = 1+Q/bmax
    point.cache_clear()
    tau = latency(B("1.8"))
    P,d = 5*tau,2*tau
    assert 19*tau > 1+Q/D(".08") and d > "1.25"
    assert a/4-h(B(1))/2 > 0
    assert D("1.2")*B("1.2").exp() < 4
    J,K = D("1.8")*B(".6").exp(),D("1.8")*B("1.2").exp()
    s,u = latency(J),latency(K)
    assert 0 < tau < 1 and ".04" < s < 1 and ".04" < u < s
    e2,e3 = 3*s+3*u,2*s+4*u


@lru_cache(maxsize=2048)
def point(x,g):
    # Newton proposes a root. Only the two interval signs certify it.
    k = a.lo
    t = (D(".9")-x)/(k*g)
    for _ in range(13):
        v = x*(-t/2).exp()+g*k/(k-D(".5"))*((-t/2).exp()-(-k*t).exp())
        if abs(v-D(".9")) < D("1e-63"):
            break
        t -= (v-D(".9"))/(g*k*(-k*t).exp()-v/2)
    lo,hi = B(t-D("1e-60")),B(t+D("1e-60"))
    def charge(r):
        return x*(-r/2).exp()+g*h(r)
    assert 0 < lo < hi < 1 and charge(lo) < ".9" < charge(hi)
    return B(lo.lo,hi.hi)


def latency(g,x=Z):
    assert x < ".9" and x.lo>=0 and g > 0
    return B(point(x.hi,g.hi).lo,point(x.lo,g.lo).hi)


def span(x,g,length):
    # No arrivals or expiries in the open interval. The derivative
    # times exp(t/2) decreases. Positive final slope rules out a peak.
    assert 0 < length and x < ".9"
    if g.hi==0:
        return None,(x*(-length/2).exp() if x.hi else Z)
    assert length.hi<=D("1.00001")
    end = x*(-length/2).exp()+g*h(length)
    if end > ".9":
        v = latency(g,x)
        assert v < length and g*a*(-a*v).exp() > ".45"
        return v,None
    assert end < ".9"
    if not g*a*(-a*length).exp() > end/2:
        # Bound the two summands separately, also for a possible peak.
        for j in range(32):
            assert x*(-length*j/64).exp()+g*h(length*(j+1)/32) < ".9"
    return None,end


def mark(b,fire,opened,t,count):
    # t is inside protection. Every MARK that changes b is integrated
    # to its end or the cap. No unresolved partial MARK is allowed.
    if b==bmax or opened < t+D(".02"):
        return b,opened
    assert opened > t+D(".02")
    c = min(D(".1")*count,bmax-b)
    w = -(1-2*B(c)/count).ln()/M
    mu = D(".02")+1/M-w/((M*w).exp()-1)
    if t+D(".04") < fire+1:
        opened = fire+1+Q/(b+c)
    else:
        assert fire+1 < t+D(".02")
        opened = (b*opened+c*(t+mu))/(b+c)
    assert opened > t+D(".02")+w
    return b+c,opened


def suffix(z):
    if z < "1.10":
        return B(".6")
    if z > "1.25":
        return Z
    assert "1.10" < z < "1.25"
    return D(".8")*((-a*(z-D("1.10"))/D(".15")).exp()-D(".25"))


def update(g,dose):
    if g is cap or not dose.hi:
        return g
    q = g*dose.exp()
    assert q < 4 or q > 4
    return cap if q > 4 else q


class Relay:
    def __init__(self,level=0):
        self.b = bmax if level else D(".08")
        self.g = [v*B(D(".6")*level).exp() for v in nominal] if level else list(nominal)
        self.open = self.last = self.fire = B(-100)
        self.x = Z
        self.level = level

    def send(self,t):
        assert t > self.last+D("1.25")
        v = sum(self.g)
        z = Z
        x = self.x*((1+self.last-t)/2).exp() if self.x.hi else Z
        self.last = t
        if t < self.open:
            assert x.hi==0
            self.b,self.open = mark(self.b,self.fire,self.open,t,3)
            z = self.open-t
        else:
            assert self.open < t
        self.lag = z
        if z > 1:
            self.x = Z
        else:
            assert z < 1
            r,self.x = span(x,v*(-a*z).exp(),1-z)
            if r is not None:
                assert r+z > ".04"
                self.fire = t+z+r
                self.open = self.fire+1+Q/self.b
                self.x = Z
                return self.fire
        dose = suffix(z)
        assert dose.hi==0 or dose.lo==dose.hi==D(".6")
        if dose.hi:
            self.g = [update(g,dose) for g in self.g]
            self.level += 1
        return None


class Loop:
    """One reader. Input 0 on each trial, 1 after two steps, 2 from relay 6."""
    def __init__(self,start=None):
        levels = (0,)*6 if start is None else (1,1,1,2,2,2)
        self.line = [Relay(k) for k in levels]
        self.queue = [(n*P+j*d,j) for n in range(65) for j in (0,1)]
        self.last = [B(-100)]*3
        self.b,self.g,self.fire = D(".08"),list(nominal),None
        if start is not None:
            self.b,self.g,self.fire = bmax,[cap]*3,start
            self.last[0] = self.queue.pop(0)[0]
            assert D(".04") < start < 1

    def forward(self,omit=False):
        t = self.fire
        for c in self.line:
            t = c.send(t)
            if t is None:
                assert not omit
                return
        assert t > self.fire
        if not omit:
            # Each arriving echo is inserted by disjoint enclosures.
            k = 0
            while self.queue[k][0] < t:
                k += 1
            assert t < self.queue[k][0]
            self.queue.insert(k,(t,2))
        return t

    def pop(self):
        t,j = self.queue.pop(0)
        assert self.last[j]+D("1.25") < t
        self.last[j] = t
        return t,j

    def next(self):
        # The preceding firing cleared the charge. The admissions now
        # run from the next opening until the first new threshold hit.
        f = self.fire
        # A negative empty interval before the first L only fixes
        # the origin. At birth the reader is already open at rest.
        o = f+1+Q/self.b if f is not None else B(-1)
        pending = []
        while self.queue[0][0] < o:
            t,j = self.pop()
            assert f < t
            if self.b < bmax and pending:
                assert pending[-1][0]+D(".04") < t
            self.b,o = mark(self.b,f,o,t,1)
            pending.append((t,j))
        assert o < self.queue[0][0]
        # Gains to use for raw inputs. A dose is final before the next
        # contact on that port. Correct the last dose at the actual FIRE.
        x,time = Z,o
        temp = self.g[:]
        pulses,active = [],[]
        def add(t,j):
            pulses.append((t,j))
            if t+1 > o:
                active.append((t,temp[j]))
            else:
                assert t+1 < o
            temp[j] = update(temp[j],suffix(o-t))
        for t,j in pending:
            add(t,j)
        while True:
            stop = self.queue[0][0]
            expire = False
            if active:
                end = active[0][0]+1
                if end < stop:
                    stop,expire = end,True
                else:
                    assert stop < end
            power = sum((g*(-a*(time-t)).exp() for t,g in active),Z)
            r,x = span(x,power,stop-time)
            if r is not None:
                self.fire = time+r
                assert self.fire < stop
                break
            time = stop
            if expire:
                active.pop(0)
            else:
                add(*self.pop())
        for t,j in pulses:
            age = self.fire-t
            if self.g[j] is not cap and not age < "1.10":
                assert age > "1.10"
                self.g[j] = update(self.g[j],suffix(o-t)-suffix(age))
            if self.b < bmax and not age > ".04":
                assert 0 < age < ".02"
                self.b = min(bmax,self.b+D(".1"))
        return self.fire

    def levels(self):
        return tuple(v.level for v in self.line)


def height(p):
    assert R-1 < p < R
    return 4*(-a*(R-p)).exp()


def endval(p):
    return height(p)*h(1+p-R)


def combined(p,e):
    # Both active from reopening to the next crossing.
    assert e < p
    v = latency(height(e)+height(p))
    assert R+v < 1+e and v > s
    return R+v


def two(r):
    # At r all six relays take their next inputs fully open.
    v = r+combined(d-r,e2)
    w = v-P+combined(P-v,e2)
    assert 0 < w < 1 and 0 < d-w < R-1
    assert endval(e2) < ".9" and P-w > 1+e2
    x = endval(e2)*((1+e2+w-P)/2).exp()
    nxt = latency(cap,x)
    assert P+nxt-w > R+s and P+nxt-w-e2 > "1.25" and ".04" < nxt < 1
    return v,w,nxt


def silent(p,e):
    assert e < p
    assert (height(e)+height(p))*h(1+e-R) < ".9"
    assert endval(e)*((e-p)/2).exp()+endval(p) < ".9"
    assert a > ".45"  # positive threshold slope under the final input


def three(r):
    p = d-r
    assert e3 < p
    x = (height(e3)+height(p))*h(1+e3-R)
    assert x < ".9"
    v = r+1+e3+latency(4*(-a*(1+e3-p)).exp(),x)
    assert v < d+1 and v-r > R+s
    silent(P-v,e3)
    assert d > 1
    x = endval(P-v)*((1-d)/2).exp()+endval(e3)*((1+e3+v-P-d)/2).exp()
    w = d+latency(cap,x)
    assert P+w-v > R+s and ".04" < w-d < 1
    # The next first contact comes after reopening but before echo
    # expiry. The actual crossing is strictly after that expiry.
    overlap = 1+e3+w-P
    assert R < P-w and 0 < overlap < 1 and endval(e3) < ".9"
    assert height(e3)*h(1+e3-R)+4*h(overlap) < ".9"
    z = latency(cap,endval(e3)*(overlap/2).exp())
    assert overlap < z < 1
    gap = P+z-w
    assert R+u < gap < R+s
    lag = R+s-gap
    f = lag+latency(J*(-a*lag).exp())
    assert ".04" < f < 1 and f > s and gap+f-s > R+s
    adjusted = e3+f-s
    silent(d-z,adjusted)
    assert z+adjusted+1 < P and d+1 < P
    x = endval(d-z)*((1+d-P)/2).exp()+endval(adjusted)*((1+adjusted+z-P)/2).exp()
    nxt = latency(cap,x)
    assert ".04" < nxt < 1 and P+nxt-z-(f-s) > R+s
    assert P+nxt-z-adjusted > "1.25"
    return v,w,z,lag,adjusted,nxt


def dlat(t):
    # Derivative in the initial excess, for a full pulse of gain four.
    return -(-t/2).exp()/(4*a*(-a*t).exp()-D(".45"))


def slopes(i,band):
    v,w,r = two(i)
    def stretch(p,gap):
        t = gap-R
        hp = a*(-a*t).exp()-h(t)/2
        return 1+a*height(p)*h(t)/((height(p)+height(e2))*hp)
    x = endval(e2)*((1+e2+w-P)/2).exp()
    slope2 = dlat(r)*x/2*stretch(d-i,v-i)*stretch(P-v,P+w-v)
    # Differentiate the three-trial map from the firing in its first
    # trial, including the partially admitted triplet at relay 2.
    v,w,z,lag,adj,r = three(band)
    def grad(p):
        return a+(a-D(".5"))*endval(p)
    dv = 1+a*height(d-band)*h(v-band-R)/(4*a*(-a*(v-d)).exp()-D(".45"))
    dx = endval(e3)*((1+e3+v-P-d)/2).exp()/2-grad(P-v)*((1-d)/2).exp()
    dw = dlat(w-d)*dx*dv
    dz = dlat(z)*endval(e3)*((1+e3+w-P)/2).exp()*dw/2
    f = adj-e3+s
    de = (1+D(".9")*a/(J*a*(-a*f).exp()-D(".45")))*(dw-dz)
    dx = ((grad(adj)*de+endval(adj)*(dz+de)/2)*((1+adj+z-P)/2).exp()
          -grad(d-z)*dz*((1+d-P)/2).exp())
    return slope2,dlat(r)*dx


i2 = B(".103",".107")
inner = B(".104550099",".104550101")
i3 = B(".07230",".07323")


def inside(x,i):
    assert i.lo < x.lo <= x.hi < i.hi, (fmt(x,12),fmt(i,12))


def limits():
    print("Ordinary",fmt(tau,10),"trial",fmt(P,10),"L to M",fmt(d,10))
    print("Minimum protection",fmt(R,10),"relay latencies",fmt(s,10),fmt(u,10))
    print("Triplet gains",fmt(J),fmt(K))
    print("Full routes",fmt(e2,10),fmt(e3,10))
    print("Expiry excess, first return alone",fmt(endval(e2)),
          "M alone",fmt(endval(d-inner)))
    assert endval(e2) < ".9" and endval(d-inner) < ".9"
    for i in (i2,inner):
        values = two(i)
        inside(values[-1],i)
        assert values[0]+e2 < P and values[1]+e2 < P
        print("Two from",fmt(i,9),"v w next",*(fmt(t,11) for t in values))
    values = three(i3)
    inside(values[-1],i3)
    assert values[0]+e3 < P and values[1]+e3 < P and values[2]+values[4] < P
    print("Three from",fmt(i3,5),"v w z lag return next")
    print(*(fmt(t) for t in values))
    g2,g3 = slopes(i2,i3)
    assert "-.071" < g2 < "-.066" and "-.194" < g3 < "-.188"
    print("Slopes",fmt(g2),fmt(g3))
    # A full cut after acquisition. At each L the reader is open.
    top = latency(cap)
    assert ".19" < top < ".195" and P-top > R+s and P > d+1
    assert R-1 < d-top and d < R and endval(d) < ".873"
    ceiling = endval(d)*((1+d-P)/2).exp()
    assert ceiling < ".53" and ceiling+4*h(B(".04")) < ".9"
    print("Cut, maximum expiry",fmt(endval(d)),"next L excess at most",fmt(ceiling))


def section(c,n,i,levels,omit=False):
    # At the first firing of the designated trial. No old echo is
    # pending. Each relay takes its new input open and free of charge.
    assert c.b==bmax and all(g is cap for g in c.g)
    assert all(v.b==bmax and v.x.hi==0 for v in c.line)
    assert c.levels()==levels and all(j!=2 for _,j in c.queue)
    assert c.queue[0][1]==1 and c.fire > c.last[2]+D("1.25")
    assert ".04" < c.fire-c.last[0] < 1
    inside(c.fire-n*P,i)
    t = c.forward(omit)
    assert t is not None and all(v.lag.hi==0 for v in c.line)


def trial_number(t):
    n = int(t.lo/P.lo)
    assert n*P < t < (n+1)*P
    return n


def birth():
    c = Loop()
    hits = [0]*38
    print("Birth. Trial, first firing after L, relay doses before forwarding.")
    while True:
        t = c.next()
        n = trial_number(t)
        if n in (1,14,18,21,24,26,38) and (n==38 or not hits[n]):
            print(f"{n:2}",fmt(t-n*P,11),c.levels())
        if n==38:
            section(c,n,inner,(1,1,1,2,2,2))
            break
        hits[n] += 1
        c.forward()
    assert hits==[0 if n in (0,2) else 2 if n in (14,18,21) or
                  (n>=24 and n%2==0) else 1 for n in range(38)]
    print("Reader 0 to 37","".join(map(str,hits)))


def lose(which):
    # Any late enough two-trial block. The incoming time ranges over
    # the whole invariant interval, with the origin translated to L.
    c = Loop(inner)
    expected = ((1,), (2,1,2,2,1,2,1,1), (2,1,2,1,2,1,2,1))[which]
    print(("First of pair","Second of pair","Single")[which],"omitted")
    hits = [0]*len(expected)
    trace = []
    for j in range(sum(expected)):
        t = c.fire
        n = trial_number(t)
        hits[n] += 1
        trace.append((n,t-n*P))
        c.forward(omit=(j==which))
        if which==1 and j==9:
            relay = c.line[0]
            assert n==5 and relay.x > ".34" and ".731" < relay.lag < ".732"
            assert c.levels()==(2,1,1,2,2,2)
            print("F1 silent, opening lag",fmt(relay.lag),"expiry excess",fmt(relay.x))
        else:
            assert c.levels()==((2,1,1,2,2,2) if which==1 and j>9 else (1,1,1,2,2,2))
        c.next()
    assert tuple(hits)==expected
    n = len(expected)
    print("Counts before re-entry","".join(map(str,hits)))
    if which==1:
        for i,t in trace:
            print(f"  +{i}  {fmt(t)}")
        section(c,n,i3,(2,1,1,2,2,2))
    else:
        section(c,n,i2,(1,1,1,2,2,2))
        if which==2:
            assert c.fire-n*P > inner.hi
    print("Re-entry",n,fmt(c.fire-n*P,11),c.levels())


def main():
    setup()
    limits()
    birth()
    for which in range(3):
        lose(which)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 80
        main()
