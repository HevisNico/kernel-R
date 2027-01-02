"""Compressed sampling of the exact survival law for prescribed paths.
This separate audit does not drive the circuit. Python 3.10+ standard library.
"""
from math import asin, log1p, sqrt, pi
from random import Random
from statistics import mean, stdev


def paths(m):
    n = 2*m**4
    # Return cumulative east steps, prescribing a route independently of marks.
    yield "alternating", [i//2 for i in range(n+1)]
    yield "corner", [(5*i+4*min(i,n-i))//10 for i in range(n+1)]
    yield "smooth", [(5*i*n+4*i*(n-i))//(10*n) for i in range(n+1)]
    B = m*m
    yield "blocks", [(i//(2*B))*B + min(i%(2*B),B) for i in range(n+1)]


def count(prefix, rho, rng):
    # For one pulse interval, P(none) = exp(-rho * east * north).
    # Inverse sampling by searching for the first passage of an exponential
    # variate. The number of simulated hops can be much larger than in wires.py.
    n = len(prefix)-1
    fired = origin = 0
    while origin < n:
        level = -log1p(-rng.random()) / rho
        a = prefix[origin]
        left, right = origin+1, n+1
        while left < right:
            mid = (left+right)//2
            east = prefix[mid]-a
            if east*(mid-origin-east) > level:
                right = mid
            else:
                left = mid+1
        if left > n:
            break
        fired += 1
        origin = left
    return fired


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    rng = Random(8527)
    repeat = 40
    print(f"Same endpoints on [0,1], {repeat} trials. No restart at a turn.")
    print("Compressed sampling, no physical pulse circuits in this file.")
    print("m    hops    path            ticks     calibrated   SE      ratio to rest")
    for m in (4,8,16):
        n = 2*m**4
        rho = -log1p(-1/(m*m))
        unit = sqrt(pi)/(n*sqrt(rho))
        for name, prefix in paths(m):
            assert prefix[0] == 0 and prefix[-1] == n//2
            assert all(y-x in (0,1) for x,y in zip(prefix,prefix[1:]))
            draws = [count(prefix,rho,rng) for _ in range(repeat)]
            if name == "alternating":
                rest = mean(draws)
            if name == "blocks":
                assert max(draws) <= 2*m*m
            print(f"{m:2}  {n:6}  {name:12}  {mean(draws):8.2f}    "
                  f"{unit*mean(draws):.5f}    {unit*stdev(draws)/sqrt(repeat):.5f}   {mean(draws)/rest:.6f}")
    print("Limits: alternating 1, corner 0.6, smooth",
          f"{(.6+asin(.8)/.8)/2:.7f}, blocks 0")


if __name__=="__main__":
    main()
