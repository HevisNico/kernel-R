"""Interval checks for enough.tex. Python 3.10+ and the local trace.py.

All times are computed from the launch and the R parameters. Double
precision only proposes brackets. Strict interval signs certify roots.
The return equations use local intervals, not a global event queue.
"""
from decimal import Decimal as D, localcontext
from math import exp, log
from pathlib import Path
from runpy import run_path
from copy import copy

lib = run_path(str(Path(__file__).with_name("trace.py")))
B, h = lib["Box"], lib["h"]
half, weak = D(".5"), D(".3")
k = log(4)


def hh(t):
    return k/(k-.5)*(exp(-t/2)-exp(-k*t))


def mid(x):
    return float((x.lo+x.hi)/2)


def fmt(x):
    assert x.hi-x.lo < D("1e-8")
    return f"{mid(x):.8f}"


def hp(t):
    return a*(-a*t).exp()-h(t)/2


def bracket(evaluate, propose, lo, hi):
    """Propose a zero for an increasing function. Certify the endpoints."""
    for _ in range(52):
        t = (lo+hi)/2
        if propose(t) < 0:
            lo = t
        else:
            hi = t
    m = D(str(t))
    rad = D("3e-15")
    for _ in range(25):
        if evaluate(B(m-rad)) < 0 < evaluate(B(m+rad)):
            return B(m-rad,m+rad)
        rad *= 2
    raise AssertionError("Unresolved root")


def latency(g,x=B(0)):
    # The derivative times exp(t/2) decreases. At .9 the slope is
    # positive throughout the pulse for all the gains used here.
    assert g*a/4 > ".45" and x.hi >= 0 and x < ".9"
    x = B(max(D(0),x.lo),x.hi)  # charge above rest is nonnegative
    G,X = mid(g),mid(x)
    u = bracket(lambda t: x*(-t/2).exp()+g*h(t)-D(".9"),
                lambda t: X*exp(-t/2)+G*hh(t)-.9,0.,1.)
    assert ".04" < u < 1
    return u


def advance(s,x,u):
    """Unaided firing at u, new firing at u-r after input at u-s."""
    S,X,U,J = mid(s),mid(x),mid(u),mid(G)
    def f(r):
        return D(".9")-x*((r-u)/2).exp()-G*h(u-r)-weak*h(s-r)
    r = bracket(f,lambda t: .9-X*exp((t-U)/2)-J*hh(U-t)-.3*hh(S-t),0.,S)
    assert 0 < r < s and u-r > ".04"
    return r


def expiry(z,g):
    if z > 1:
        return B(0)
    assert 0 < z < 1
    return g*(-a*z).exp()*h(1-z)


def lag(b,p,count=1):
    """Age of a raw contact at reopening after count simultaneous MARKs."""
    c = min(D("1.1")-b,D(".1")*count)
    if not c:
        z = R-p
    elif p+D(".04") < 1:
        z = 1+Q/(b+c)-p
    else:
        assert p+D(".02") > 1
        width = -(1-2*B(c)/count).ln()/M
        mean = D(".02")+1/M-width/((M*width).exp()-1)
        z = (Q-b*(p-1)+c*mean)/(b+c)
    assert z > ".04"
    return z,b+c


def exposed(g,z):
    if z > "1.25" or g.lo == g.hi == 4:
        return g
    if z < "1.10":
        dose = B(".6")
    else:
        assert "1.10" < z < "1.25"
        dose = D(".8")*((-a*(z-D("1.10"))/D(".15")).exp()-D(".25"))
    new = g*dose.exp()
    assert new > 4 or new < 4
    return B(4) if new > 4 else new


def setup():
    global a,Q,M,R,R0,H,tau,d,G,x0,v0,v,m,cap,main,theta,crit,seed
    lib["configure"]()
    a,Q,M = B(4).ln(),B("2.5").ln(),B("1.25").ln()/D(".02")
    R,R0,H = 1+Q/D("1.1"),1+Q/D(".08"),h(B(1))
    tau = latency(B("1.8"))
    d = 2*tau
    assert d > "1.25" and D("1.5")*H < ".9" and hp(B(1)) > 0
    G = weak+D("1.2")*B(".6").exp()
    x0 = D("1.2")*H*((1-3*tau)/2).exp()
    v0,v = latency(G,x0),latency(G)
    m = 19*tau+v
    for u,x in ((v0,x0),(v,B(0))):
        left = u-D(".12")
        assert left > ".04"
        low = G*hp(u)-x*(-left/2).exp()/2
        high = G*hp(left)-x*(-u/2).exp()/2
        assert low > 0
        assert weak*a/(low+weak*a) < ".21"
        assert weak*hp(B(".12"))/(high+weak*hp(B(".12"))) > ".08"
    assert D(".12")*D(".21")**4 < D(".00024")
    assert m-D(".00024") > "13.032" and 19*tau+v0-D(".00024") > "12.846"
    assert D("13.192")-D(".00024")-tau > R0 and D("12.846") > R0
    assert D("13.192")-v > R0
    assert D(".9")*((1+d-D("13.032"))/2).exp() < ".0044"
    assert m-D(".00024")+D(".16") > "13.192"
    assert m+D(".16") > "13.19224"
    assert D(".0044")+D("4.6")*h(B(".16")) < ".9"
    assert D("1.8")*a*(-a*tau).exp()-D(".45") > ".53"
    assert 1+D(".0044")/D("1.06") < D("1.005")
    assert D("1.005")*D(".21")**4 < D(".002")
    cap = B(4)
    main = {0:D("1.5")*B(".6").exp(),1:D("1.2")+weak*B(".6").exp(),
            3:D("1.2")+weak*B("1.8").exp()}
    seed = {i:latency(g) for i,g in main.items()}
    crit = bracket(lambda p: expiry(R-p,cap)-D(".9"),
                   lambda p:4*exp(-k*(mid(R)-p))*hh(1-mid(R)+p)-.9,1.3,1.4)
    theta = {i:d+v-u-crit for i,u in seed.items()}
    print("Ordinary step",fmt(tau),"regular gate",fmt(v),"critical interval from FIRE to echo",fmt(crit))
    for i in main:
        print(f"H{i}  main gain {fmt(main[i])}  from rest {fmt(seed[i])}  lead cutoff from rest {fmt(theta[i])}")
    # Future control after the finite prefix. Positive residuals can
    # advance, but cannot delay, the main firing.
    assert theta[3] > theta[0] > ".034"
    assert D(".9")*((1+d+v-D("13.192"))/2).exp() < ".0049"
    assert D(".0049")+main[1]*h(B(".70")) < ".9"
    assert d+v-D(".70") < crit
    assert D(".0049")+main[3]*h(B(".276")) < ".9"
    assert D(".0049")+main[0]*h(B(".317")) < ".9"
    assert d+v-D(".276") < "1.425"
    # Smallest separation of a successful doublet is at largest p.
    assert 4*(-a*(R-D("1.425"))).exp()*h(D("2.25")-R) < ".9"
    assert crit+1 < "2.346" and R-D("1.425") > ".04"
    # One could omit the middle background drive at A1 on the
    # decision lap. The observer hears no change before its decision.
    assert D(".9")-weak*H > ".732" and 2*weak*H < ".9"
    # Isolated arrivals far from any firing. One more dose forces
    # a crossing on the next full pulse, even without background.
    for gain,n in ((weak,3),(D("1.2"),1)):
        low = gain*B(D(".6")*(n-1)).exp()*H
        high = gain*B(D(".6")*n).exp()*H
        assert low+D(".9")*B("-9.5").exp() < ".9" < high
        print(f"Gain {gain}  maximum uncovered contacts {n}  next full pulse {fmt(high)}")
    assert D("26.38") > R0+D("1.25")


def hub_table():
    b,g = D(".08"),B("1.2")
    states = []
    for n in range(12):
        z,b = lag(b,d)
        e = expiry(z,g)
        g = exposed(g,z)
        assert e < ".873"
        states.append((e,g+D(".6")))
    assert states[0][0].hi == 0 and b == D("1.1") and g.lo == g.hi == 4
    assert z.lo <= (R-d).hi and z.hi >= (R-d).lo
    return states


def clocks(mode):
    # Times measured from the selected root's firing.
    def terminal(steps,c):
        assert steps*tau > "1.25"
        return latency(D("1.8")+D(c)*(B(".6").exp()-1),
                       D(c)*H*((1-steps*tau)/2).exp())
    wc,wa = terminal(6,".6"),terminal(mode,".3")
    lead = wa-wc
    A = 9*tau+wa
    T = 12*tau+wc+v0
    assert ".09" < lead < ".12"
    print(f"Start {mode}  initial lead {fmt(lead)}  first test {fmt(T)}")
    yield A
    table = hub_table()
    for n in range(802):
        u,x = (v0,x0) if n==0 else (v,B(0))
        c = d+u-lead
        assert c > "1.25"
        # Centre the recurrence. The derivative of the next lead
        # and of the transit is between 0 and 1. Propagating the
        # uncentred subtractions would lose this correlation.
        center = B((lead.lo+lead.hi)/2)
        deviation = lead-center
        loss = center
        for i in range(4):
            loss = advance(loss,x,u)
            if i==0:
                first = center-loss
        e,j = table[min(n,11)]
        z = 19*tau+u
        y = e*((1+d-z)/2).exp()
        base = latency(j,y)
        adjusted = latency(j,y*(loss/2).exp())
        P = z+base
        distance = max(deviation.hi,-deviation.lo)
        error = B(-distance,distance)
        flight = z-loss+adjusted+D(".002")*error
        assert flight > "13.192" and P > "13.192"
        if n:
            assert P > "13.19224"
        shortage = D(".9")-x*((lead-u)/2).exp()-G*h(u-lead)
        yield (n,T,lead,c,flight,shortage,center-loss+error),first+error
        nxt = center-loss+(adjusted-base)+error
        assert 0 < nxt < lead and nxt.hi-nxt.lo < D("1e-8")
        lead = nxt
        T += P+(v-u)


class Reader:
    def __init__(self,i,A):
        self.i = i
        self.b,self.right = D(".08"),B(".3")
        self.x = B(0)
        self.answers = []
        self.last = None
        for j in range(i):
            end = self.x*(-d/2).exp()+weak*B(D(".6")*j).exp()*H
            assert self.x*((1-d)/2).exp()+weak*B(D(".6")*j).exp()*H < ".9"
            assert end < ".9"
            self.x = end
        if i:
            self.x *= ((1+(i-1)*d-A)/2).exp()

    def step(self,row,omit=False):
        n,T,s,c,P,Dq,transit = row
        if n==0 and self.i==0:
            assert D("1.5")*H*((1-c)/2).exp()+weak*H < ".9"
            e = D("1.5")*H*(-c/2).exp()+weak*H
            self.x = e*((1+c-P)/2).exp()
            self.right *= B(".6").exp()
            return False,None
        u = latency(main[self.i],self.x)
        if self.last is not None:
            assert self.last+u > R0+tau
        self.last = P-u
        p = c-u
        assert 0 < p < R
        if n>=20:
            assert self.b == D("1.1") and self.right.lo == self.right.hi == 4
            assert self.x < ".0049"
        if omit:
            assert n>=20
            self.x = B(0)
            return False,None
        z,self.b = lag(self.b,p)
        e = expiry(z,self.right)
        assert e < ".9" or e > ".9"
        if e > ".9":
            assert n>=20 and crit < p < "1.425"
            self.x = B(0)
            self.answers.append(n)
            return True,p-crit
        self.right = exposed(self.right,z)
        self.x = e*((1+c-P)/2).exp()
        return False,p-crit


def follower():
    # The next cell hears only the reader's triplets. One regular
    # spike per lap until it begins to transmit doublets as well.
    b = D(".08")
    sep = B("2.25","2.346")
    for count in (1,2,3):
        if count<=2:
            Gf,u = B("1.8"),tau
        else:
            Gf = D("1.8")*B(".6").exp()
            assert Gf*h(B(".251")) > ".9"
            assert D(".0044")+Gf*h(B(".247")) < ".9"
            u = B(".247",".251")
        z,b = lag(b,sep-u,3)
        if count==1:
            assert z > "1.25" and b == D(".38")
        if count==2:
            assert ".97" < z < "1.10" and b == D(".68")
            assert Gf*(-a*z).exp()*h(1-B(z.lo)) < ".02"
            assert D(".02")*B("-4").exp() < ".0044"
        if count==3:
            assert ".18" < z < ".26" and b == D(".98")
            assert expiry(B(z.hi),Gf) > ".9"
            assert sep-u > 1+Q/b
        print(f"Doublet {count}  reopening lag {z.report()}  b {b}")
    assert D("13.12")-D("2.346")-1 > 1+Q/D(".38")


def pairs(core):
    x = D("1.2")*H*((1-5*tau-v0)/2).exp()
    vk = latency(G,x)
    assert 5*tau+v0 > "1.25" and vk < v
    row,ell = next(core)
    for nxt,new_ell in core:
        n,T,s,c,P,Dq,transit = row
        # The second reader D receives A1 on LM and K on R.
        # Its time origin for this lap is T+ell. K has its own primer.
        delta = d+(vk if not n else v)-ell
        flight = nxt[1]-T+new_ell-ell
        assert flight > "13.192" and delta > "1.25" and 0 < ell < s
        assert nxt[1]-T-v > R0
        yield row,(n,T,s,delta,flight,Dq,transit),ell
        row,ell = nxt,new_ell


def boundary(cell,delay):
    """The latest acceptable delay, fixed by state before this pair.
    The reference is C hub for H, test for D. At reference+limit
    the old charge has decayed independently of the LM date.
    """
    assert cell.b==D("1.1") and cell.right.lo==4
    limit = d+v-crit
    y = cell.x*((delay-limit)/2).exp()
    gain = main[cell.i]
    width = bracket(lambda t: gain*h(t)+y-D(".9"),
                    lambda t: mid(gain)*hh(t)+mid(y)-.9,0.,1.)
    assert 0 < width < 1 and 0 < limit < 1
    return limit-width


def equivalent_deficit(cut):
    # On a regular intact lap use the unaided A1 response to invert
    # ell(s). This conversion is for the audit, never the reader.
    assert 0 < cut < ".12"
    y = weak*h(cut)
    age = bracket(lambda t: G*h(t)+y-D(".9"),
                  lambda t: mid(G)*hh(t)+mid(y)-.9,0.,1.)
    s = v+cut-age
    assert 0 < s < ".12"
    return D(".9")-G*h(v-s)


def trial(mode):
    core = clocks(mode)
    A = next(core)
    cells = {i:Reader(i,A) for i in (0,1,3)}
    cells["D"] = Reader(0,A)
    twins,before = {},{}
    records = {i:[] for i in cells}
    for simple,actual,ell in pairs(core):
        n,T,s,c,P,Dq,transit = simple
        for i,cell in cells.items():
            row = actual if i=="D" else simple
            name = "D" if i=="D" else f"H{i}"
            records[i].append(row)
            previous = copy(cell)
            answer,margin = cell.step(row)
            if answer and len(cell.answers)==1:
                assert n>20 and i!=1
                total = (11 if mode==8 else 14)+54*n+8
                for other in cells.values():
                    count = sum(r<n for r in other.answers)
                    total += count+max(0,count-2)
                print(f"{name} first {n}  test {fmt(T)}  prior FIREs {total}  lead {fmt(s)}"
                      f"  A1 deficit {fmt(Dq)}  A1 latency {fmt(ell)}  A4 transit {fmt(transit)}")
                delay = ell if i=="D" else s
                cut = boundary(previous,delay)
                assert cut > delay
                if i=="D":
                    assert cut < s and Dq < equivalent_deficit(cut)
                    print(f"D cutoff {fmt(cut)}, equivalent intact A1 deficit {fmt(equivalent_deficit(cut))}")
                    # Removing only the test to A1 delays its FIRE by
                    # s-ell. Extra decay cannot make D respond earlier.
                    assert margin-(s-ell) < 0 and margin > 0
                    print(f"D interval above critical by {fmt(margin)}, loss delays A1 by {fmt(s-ell)}")
                other = copy(before[i])
                other.answers = []
                other.step(records[i][-2],omit=True)
                assert previous.b == other.b == D("1.1") and other.x.hi == 0
                assert previous.right.lo == other.right.lo == 4
                assert previous.x > 0
                clean = boundary(other,delay)
                assert clean < delay
                print(f"{name} cutoff intact {fmt(cut)}, after one silent loss {fmt(clean)}")
                now,low = other.step(row)
                assert not now and low < 0
                twins[i] = (other,margin,low,n)
            elif i in twins:
                other,high,low,start = twins[i]
                if n==start+1:
                    delay = ell if i=="D" else s
                    cut = boundary(previous,delay)
                    changed = boundary(other,delay)
                    assert cut < delay < changed
                    print(f"{name} next delay {fmt(delay)}, cutoffs {fmt(cut)} {fmt(changed)}")
                alt,shift = other.step(row)
                if n==start+1:
                    assert alt and not answer and margin < 0 < shift
                    assert Dq < records[i][-2][5]
                    print(f"{name} p minus critical, intact {fmt(high)} {fmt(margin)}"
                          f"  after one silent loss {fmt(low)} {fmt(shift)}")
                if alt and answer:
                    assert other.x.hi == cell.x.hi == 0
            before[i] = previous
    assert s < ".034" and not cells[1].answers
    expected = {8:{3:(277,289),0:(724,756),"D":(593,625)},
                5:{3:(122,136),0:(570,602),"D":(439,471)}}
    for i in (3,"D",0):
        name = "D" if i=="D" else f"H{i}"
        hits = cells[i].answers
        first,stable = expected[mode][i]
        assert hits == list(range(first,stable,2))+list(range(stable,801))
        print(f"{name}: alternate from {first}, every lap from {stable}, follower copies from {hits[2]}")
        # Identify all differences, then prove a common reset.
        alt = twins[i][0].answers
        different = sorted(set(hits)^set(alt))
        common = min(set(hits)&set(alt))
        assert different == list(range(first,common))
        assert sorted(set(hits[2:])^set(alt[2:])) == list(range(first+4,common))
        assert common >= stable and common < 800 and alt[2]==first+5
        assert set(hits)&set(alt)==set(range(common,801))
        print(f"{name} after silent loss: {len(different)} opposite decisions, "
              f"{len(different)-4} downstream, joint doublet {common}, same dates from {common+1}")
    print("H1 has no second firing. Lead at 800",fmt(s))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 44
        setup()
        follower()
        for start in (8,5):
            trial(start)
