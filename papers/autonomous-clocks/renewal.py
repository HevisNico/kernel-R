"""An analytic audit, separate from the pulse circuit. Python 3.10+.

This file never supplies the network with a schedule or classifier. The long
round trips are compressed samples of the renewal model, not pulse runs.
"""
from math import exp, expm1, fsum, log1p, sqrt, pi, comb
from random import Random
from statistics import mean, stdev


def mean_hops(p, q, tol=1e-12):
    """E[N] via the negative binomial generating function.
    Bound the omitted tail by a geometric series. The tolerance excludes
    floating-point roundoff. log1p and expm1 avoid subtractive loss.
    """
    assert 0 < p < 1 and 0 < q < 1
    q = max(q, 1-q)
    rho = -log1p(-p)
    a = q/(1-q)
    def term(v):
        return log1p(a * -expm1(-rho*v))
    end = 1
    while True:
        t = term(end)
        bound = exp(-(end+1)*t)/((1-q)*-expm1(-t))
        if bound <= tol:
            break
        end *= 2
    return fsum(exp(-(v+1)*term(v)) for v in range(end))/(1-q)


def no_spread(p, q):
    # Wait until both directions have occurred. Then each site is a new try.
    return 1/(q*(1-q))-1 + (1-p)/p


def direct(p,q):
    # Second evaluation for moderate densities by the original survival law.
    return fsum(comb(n,u)*q**u*(1-q)**(n-u)*(1-p)**(u*(n-u))
                for n in range(500) for u in range(n+1))


def observed_ticks(word, p, rng):
    """Conditional simulation by revealing disjoint strips of virgin sites.
    If the marker adds one east step, the strip size equals the north depth,
    and conversely. No reset at the turnaround point.
    """
    u = v = ticks = 0
    rho = -log1p(-p)
    for east in word:
        if east:
            u += 1
            added = v
        else:
            v += 1
            added = u
        if rng.random() < -expm1(-rho*added):
            ticks += 1
            u = v = 0
    return ticks


def reunion():
    # Matched endpoints. Each half has a fixed composition in random order.
    # This is a finite bridge experiment distinct from IID routing.
    L = 20000
    samples = 48
    rng = Random(1772027)
    print(f"Matched endpoints, two legs of {L} hops, {samples} draws at each slope")
    print("density beta  mean ticks   SE(ticks)   ratio to rest")
    for p in (.01,.001,.0001):
        for east in (L//2, 4*L//5, 9*L//10):
            data = []
            for _ in range(samples):
                a = [1]*east+[0]*(L-east)
                b = [0]*east+[1]*(L-east)
                rng.shuffle(a)
                rng.shuffle(b)
                assert sum(a)+sum(b) == L
                data.append(observed_ticks(a+b,p,rng))
            if east == L//2:
                baseline = mean(data)
            print(f"{p:.4f}  {2*east/L-1:.1f}   {mean(data):9.3f}   {stdev(data)/sqrt(samples):7.3f}     {mean(data)/baseline:.6f}")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    for p in (.04,.2,.6):
        for q in (.5,.7,.9):
            assert abs(direct(p,q)-mean_hops(p,q)) < 1e-9
    print("Nine independent binomial sums agree.")
    print("IID routes. Ratios of rates, not means of inverse waiting times.")
    print("density   rest hops    beta=.6   beta=.8   beta=.9   no spread .8")
    for p in (.1,.01,.001,.0001,.00001,.000001,.00000001):
        base = mean_hops(p,.5)
        vals = [base/mean_hops(p,q) for q in (.8,.9,.95)]
        ctrl = no_spread(p,.5)/no_spread(p,.9)
        print(f"{p:8.1e}  {base:10.4f}   "+'  '.join(f"{r:.7f}" for r in vals)+f"   {ctrl:.7f}")
    print(f"Limit of relative interval SD: {sqrt(4/pi-1):.7f}")
    reunion()


if __name__=="__main__":
    main()
