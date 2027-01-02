"""Interval check for feedback.tex. Python 3.10+ and the local enough.py.

Strict signs on outward intervals certify the brackets. Floating point
only proposes endpoints. The graph replay uses a separate event queue.
"""
from contextlib import redirect_stdout
from decimal import Decimal as D, localcontext, ROUND_CEILING, ROUND_FLOOR
from io import StringIO
from math import exp
from pathlib import Path
from runpy import run_path

old = run_path(str(Path(__file__).with_name("enough.py")))
B,h,hh,mid,fmt,latency,advance,lag,expiry,exposed,bracket = (
    old[k] for k in ("B","h","hh","mid","fmt","latency","advance",
                     "lag","expiry","exposed","bracket"))
zero,weak = B(0),D(".3")


def outer(x):
    unit = D("1e-9")
    lo = x.lo.quantize(unit,rounding=ROUND_FLOOR)
    hi = x.hi.quantize(unit,rounding=ROUND_CEILING)
    return f"[{lo:.9f}, {hi:.9f}]"


def setup():
    global Q,a,tau,d,H,v0,v,x0,R,R0,G,J,JD,JF,f,U,crit,c,P,cut,star,table
    with redirect_stdout(StringIO()):
        old["setup"]()
    ns = old["setup"].__globals__
    Q,a,tau,d,H,v0,v,x0,R,R0,crit = (ns[k] for k in
        ("Q","a","tau","d","H","v0","v","x0","R","R0","crit"))
    G,J,JD = ns["G"],ns["main"][1],ns["main"][0]
    JF = D("1.8")*B(".6").exp()
    U,f = latency(JD),latency(JF)
    c = crit-f
    table = old["hub_table"]()
    z = 21*tau+v
    P = z+latency(B("4.6"),table[-1][0]*((1+d-z)/2).exp())
    x = D(".9")*((1+crit-P)/2).exp()
    star = bracket(lambda t:JD*h(t)+x-D(".9"),
                   lambda t:mid(JD)*hh(t)+mid(x)-.9,0.,1.)
    cut = (D(".9")-J*h(crit-d+star))/tail(c)
    assert ".58373" < cut < ".58374"
    print("Ordinary",fmt(tau),"regular gate",fmt(v),"period",fmt(P))
    print("From rest D",fmt(U),"F",fmt(f),"required separation",fmt(c))
    print("Limiting D latency",fmt(star),"critical gain",fmt(cut))


def tail(t):
    if t<1:
        return h(t)
    assert t>1
    return H*((1-t)/2).exp()


def source(count):
    # The two rings each have nineteen ordinary relays after the gates.
    def terminal(k,g):
        return latency(D("1.8")+D(g)*(B(".6").exp()-1),
                       D(g)*H*((1-k*tau)/2).exp())
    wc = terminal(6,".6")
    s = terminal(8,".3")-wc
    T = 12*tau+wc+v0
    assert ".119" < s < ".12"
    print("Initial lead",fmt(s),"first test",fmt(T))
    for n in range(count):
        u,x = (v,zero) if n else (v0,x0)
        centre = B((s.lo+s.hi)/2)
        err = s-centre
        dist = max(err.hi,-err.lo)
        error = B(-dist,dist)
        r = centre
        for j in range(4):
            r = advance(r,x,u)
            if j==0:
                ell = centre-r+error
        z = 21*tau+u
        e,g = table[min(n,11)]
        y = e*((1+d-z)/2).exp()
        base = latency(g,y)
        shifted = latency(g,y*(r/2).exp())
        # Derivative in (0,1) for both the lead and the A1 latency.
        nxt = centre-r+(shifted-base)+error
        step = z+base+(v-u)
        assert 0 < nxt < s and 0 < ell < s
        assert s-nxt < ".00024" and s.hi-s.lo < D("1e-8")
        assert step > "14.52"
        if n>=11:
            step = P
        yield ell,step,T
        T += step
        s = nxt


def meet(w,g):
    """Age Y of the first return at K's crossing."""
    W,G0 = mid(w),mid(g)
    def value(y):
        return (G0*hh(min(y,1.))*exp(-max(0.,y-1.)/2)
                +mid(J)*hh(y-W)-.9)
    y = bracket(lambda t:g*tail(t)+J*h(t-w)-D(".9"),
                value,W+.04,W+.73)
    assert ".04" < y-w < ".73" and ".04" < w < 1 and y < "1.25"
    assert g*H < ".9" and J*a*(-a*(y-w)).exp() > ".45"
    return y


def early(g,y):
    if y < "1.10":
        return g
    assert "1.10" < y < "1.25"
    return g*(D(".8")*(1-(-a*(y-D("1.10"))/D(".15")).exp())).exp()


def early_step(w,g):
    # Centre the update in g. Near 1.10 the displacement of Y and
    # the effect of g have opposite signs. Bound their joint derivative.
    y = meet(w,g)
    if y < "1.10":
        return y,g
    assert y > "1.10"
    slope = 1-D(".8")*a/D(".15")*(-a*(y-D("1.10"))/D(".15")).exp()*(
        g*tail(y)/(J*a*(-a*(y-w)).exp()-D(".45")))
    derivative = early(g,y)/g*slope
    assert "-1.05" < derivative < 1
    g0 = B((g.lo+g.hi)/2)
    return y,early(g0,meet(w,g0))+derivative*(g-g0)


def after_open(z,g):
    assert 0 < z < 1 and expiry(z,g) > ".9"
    z0 = mid(z)
    eff = g*(-a*z).exp()
    t = bracket(lambda t:eff*h(t)-D(".9"),
                lambda t:mid(eff)*hh(t)-.9,0.,1.-z0)
    assert 0 < t and z+t < 1
    return z+t


def late(y):
    # F fires f after each D firing once it has learned to copy.
    return f+after_open(R-y-f,B(4))


def sixth(g,y):
    p = late(y)
    assert "1.239" < p < "1.2501"
    z,b = lag(D(".58"),p)
    assert "1.138" < z < "1.149" and b==D(".68")
    result = exposed(g,z)
    assert ".54" < result < ".85"
    return result,z


def acquire(rows):
    # Up to lap 70, any delivered late returns expire under protection.
    # Record all possible counts. Every K charge then follows one path.
    t0 = d+latency(J,weak*H*((1-5*tau-v0)/2).exp())
    ell,step,T = rows[0]
    gap = t0-ell
    assert gap > "1.25" and D("1.5")*H*((1-gap)/2).exp()+weak*H < ".9"
    residue = (D("1.5")*H*(-gap/2).exp()+weak*H)*((1+t0-step)/2).exp()
    g,b,gr = B(".3"),D(".08"),weak*B(".6").exp()
    bf,xf = D(".08"),zero
    counts = {0}
    hits,returns = [],[]
    for n in range(1,71):
        ell,step,T = rows[n]
        r = ell+latency(JD,residue*(-ell/2).exp())
        ff = latency(JF if len(hits)>=2 else B("1.8"),xf*(-r/2).exp())
        xf = zero
        w = d-r-ff
        y = meet(w,g)
        if n==13:
            assert "1.14755" < y < "1.14756"
        else:
            assert y < "1.10"
        g = early(g,y)
        k = r+ff+y
        assert k < "2.06" and r < ".42" and k-ell > "1.25"
        z,b = lag(b,k-r)
        e = expiry(z,gr)
        if e < ".9":
            gr = exposed(gr,z)
            residue = e*((1+k-step)/2).exp()
            continue
        assert e > ".9"
        sep = k-r+after_open(z,gr)
        hits.append(n)
        residue = zero
        if len(hits)<=3:
            zz,bf = lag(bf,sep-ff,3)
            drive = JF if len(hits)==3 else B("1.8")
            if len(hits)==1:
                assert zz > "1.25" and bf==D(".38")
                continue
            if len(hits)==2:
                assert zz < "1.10" and bf==D(".68")
                ef = expiry(zz,drive)
                assert ef < ".9"
                xf = ef*((1+r+sep-step)/2).exp()
                continue
            assert bf==D(".98")
            p = sep+after_open(zz,drive)-ff-y
        else:
            assert sep-ff > 1+Q/bf and ff.lo==f.lo and ff.hi==f.hi
            p = sep-y
        returns.append(n)
        assert "1.23" < p < "1.51"
        for j in sorted(counts):
            zk,bk = lag(D(".08")+j*D(".1"),p)
            assert zk > "1.25" and bk<=D(".58")
        counts |= {j+1 for j in counts}
        print(f"Late return {n}  age {fmt(p)}  smallest lag {fmt(zk)}  early gain {fmt(g)}")
    assert counts==set(range(6)) and returns==[13,64,66,68,70]
    assert hits==[11,12]+returns and b==D("1.1") and gr.lo==gr.hi==4
    assert residue.hi==0 and ".39874" < g < ".39875"
    return g


def candidates(rows,g):
    # Continue with no sixth receipt. Evaluate each possible sixth
    # independently, including the dose due to the early arrival.
    results = {}
    for n in range(71,251):
        ell = rows[n][0]
        w = d-ell-U-f
        y,g = early_step(w,g)
        assert ell < ".087" and ell+U < ".408"
        assert ".675" < w < ".763" and c < y < "1.1005"
        if n<99:
            assert y < "1.10"
        else:
            assert y > "1.098"
            if n==99:
                assert y > "1.10"
        result,z = sixth(g,y)
        results[n] = result
        if n in (71,72,77,98,99,208,209,250):
            print(f"Sixth {n:3}  Y {fmt(y)}  lag {fmt(z)}  gain {outer(result)}")
        assert result < cut if n<=208 else result > cut
    assert g > ".43"
    return results


def resume(rows,m,g):
    # Until a doublet, the D latency lies between .31916 and U.
    # Skip a lap only if even the earliest possible arrival fails.
    low = B(".31916")
    n = m+1
    ell = rows[n][0]
    y = meet(d-ell-U-f,B(g.lo))
    assert y < c
    while n<len(rows):
        ell,step,T = rows[n]
        if B(g.lo)*tail(c)+J*h(crit-d+ell+low) < ".9":
            break
        assert B(g.lo)*tail(c)+J*h(crit-d+ell+low) > ".9"
        n += 1
    # Include two already certified failures before this bound loses
    # its sign. Their tails narrow the enclosure of the reader state.
    n -= 2
    assert n>m+1
    u = B(low.lo,U.hi)
    while n<len(rows):
        ell,step,T = rows[n]
        r = ell+u
        w = d-r-f
        # The crossing age increases with w and decreases with g.
        y = B(meet(B(w.lo),B(g.hi)).lo,meet(B(w.hi),B(g.lo)).hi)
        p = y+f
        if p > crit:
            assert y < "1.10"
            z,b = lag(D(".68"),late(y))
            assert 0 < z < "1.10" and b==D(".78") and expiry(z,g)<".9"
            assert exposed(g,z) > ".98"
            print(f"Sixth {m:3}  next and last pair {n:4}  test {outer(T)}"
                  f"  excess time {outer((p-crit))}")
            return n
        assert p < crit, (m,n,p.report(),u.report(),g.report())
        x = expiry(R-p,B(4))*((1+r+p-P-rows[n+1][0])/2).exp()
        u = B(latency(JD,B(x.hi)).lo,latency(JD,B(x.lo)).hi)
        assert u > low
        n += 1
    raise AssertionError("Search exhausted")


def hp(t):
    return a*(-a*t).exp()-h(t)/2


def bounds():
    # Pending sixth receipt. The derivative estimates are taken on
    # a slightly wider strip than the one carried from lap to lap.
    assert U < ".321"
    assert d-U-f < ".763" and D(".675") < d-D(".408")-f
    lo,hi = B(".334"),B(".427")
    rho_lo = (D(".9")-J*h(hi))/(J*a*(-a*lo).exp()-D(".45"))
    rho_hi = (D(".9")-J*h(lo))/(J*a*(-a*hi).exp()-D(".45"))
    assert rho_lo > ".17" and rho_hi < ".37"
    assert D(".8")*a/D(".15") < "7.4"
    assert D(".8")*a/D(".15")*(-a*D(".0005")/D(".15")).exp() > "7.35"
    assert D(".17")*D("7.35") > 1
    assert D(".37")*D("7.4")*D(".0005") < D(".002")
    assert D("1.185")*D(".00024") < D(".0005")
    assert (D(".9")-J*h(B(".335")))/tail(B("1.098")) < ".58"
    # Endpoint bounds for the second triplet, then the return to K.
    # At exact equality the limiting age is 1+f.
    assert late(B("1.1005")) > "1.239" and 1+f < "1.2501"
    assert B("1.239")+c-f > 1+Q/D(".98")
    q = B("1.239","1.2501")
    for i in range(5):
        assert lag(D(".08")+i*D(".1"),q)[0] > "1.25"
    z,b = lag(D(".58"),q)
    factor = exposed(B(1),z)
    assert "1.138" < z < "1.149" and "1.36" < factor < "1.44"
    assert D(".3987")*factor > ".54" and D(".58")*factor < ".85"
    assert D(".43")*factor > cut
    assert D(".58")*tail(B("1.098"))+J*h(B(".335")) > ".9"
    # At the critical age on the next lap, the gain increase exceeds
    # the reduction in both input contributions.
    assert D(".36")*D(".3987")*tail(c) > J*a*(D("1.1005")-c+D(".00024"))
    print("Pending return  rho",outer(rho_lo),outer(rho_hi),
          "sixth multiplier",outer(factor))
    # Post-sixth comparison. The threshold slope for K is positive,
    # including after the earlier pulse has expired.
    assert d-B(".318")-f < ".766"
    assert D(".85")*H+J*h(B(".04")) < ".9"
    assert D(".54")*tail(B("1.246"))+J*h(B(".48")) > ".9"
    slope = J*a*(-a*D(".48")).exp()-D(".45")
    assert slope > ".79" and 1+D(".85")*H/(2*slope) < "1.31"
    assert J*hp(B(".48")) > D(".85")*hp(B(".675"))
    assert d+B(".48") < "1.814" and B(".675")+f > R-1
    assert JD*h(B(".318"))+D(".9")*((1+B("1.814")-P)/2).exp() < ".9"
    assert JD*h(B(".31916"))+D(".9")*((1+U+crit+B(".00024")-P-B(".31916"))/2).exp() < ".9"
    assert c+D("1.31")*(U-D(".318")+D(".00024")) < "1.10"
    assert D(".54")*tail(c)+J*h(crit-d+B(".408")) > ".9"
    assert D(".59")*tail(c)+J*h(crit-d+B(".318")) > ".9"
    assert JD*hp(U)-D(".002") > "1.95"
    assert a+(a-D(".5"))*D(".9") < "2.19"
    assert (D("1.31")*D("2.19")+D(".25"))*((1+B("1.814")-P)/2).exp()/D("1.95") < ".01"
    z,b = lag(D(".68"),q)
    assert "0" < z < "1.10" and D(".54")*B(".6").exp()>".98"
    assert D(".59")*B(".6").exp()<"1.08"
    assert D("1.08")*H+D(".9")*((1+B("3.4")-P)/2).exp()+J*h(B(".04")) < ".9"
    assert B("14.52")-B("2.06")>R0 and B("14.52")-B(".42")-tau>R0
    print("After sixth: next comparison contracts by less than .01 during the pause.")


def main():
    setup()
    bounds()
    prefix = source(4118)
    rows = [next(prefix) for _ in range(251)]
    g = candidates(rows,acquire(rows))
    rows.extend(prefix)
    for m,n in zip([71,72,73,74,75,76,77,208],
                   [1718,1676,1638,1602,1569,1537,1508,4117]):
        last = resume(rows,m,g[m])
        assert last==n
    print("Sixth from 209 onward: above critical gain. No further doublet.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 44
        main()
