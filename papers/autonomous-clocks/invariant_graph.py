"""One fixed immediate-wire graph. Python 3.10+ standard library.

The heap contains only raw contacts scheduled by a FIRE. No observer
consults a clock, history label or pair index. This floating-point solver
checks the pulse regimes of the paper, not arbitrary superposed inputs.
"""
from heapq import heappop, heappush
from itertools import product
from math import exp, expm1, log
from pathlib import Path
from runpy import run_path

base = run_path(str(Path(__file__).with_name("ranging.py")))
Circuit, ALL, MID, h = (base[k] for k in ("Circuit", "ALL", "MID", "h"))
A, Q, M, E = (base[k] for k in ("A", "Q", "M", "E"))
BITS = (0, 1)
OPTIONS = (MID, (0, 1))


class Cell:
    def __init__(self):
        self.g = [.3, 1.2, .3]
        self.b = .08
        self.last = self.fire = self.open = -100.
        self.left = 0.
        self.dates = []

    def read(self, t, ports):
        assert len(set(ports)) == len(ports) and t-self.last > 1.25
        x = self.left*exp(-(t-self.last-1)/2)
        self.last = t
        g = sum(self.g[k] for k in ports)
        lag = 0.
        if self.open > t:
            assert len(ports) == 1 and x == 0 and self.open > t+.04
            if self.b < 1.1:
                new = min(1.1, self.b+.1)
                if new > 1.1-1e-12:
                    new = 1.1
                c = new-self.b
                if t+.04 < self.fire+1:
                    self.open = self.fire+1+Q/new
                else:
                    assert t+.02 > self.fire+1
                    width = -log(1-2*c)/M
                    mean = .02+1/M-width/expm1(M*width)
                    self.open = (self.b*self.open+c*(t+mean))/new
                self.b = new
            lag = self.open-t
            assert lag > .04
        def value(u):
            return x*exp(-u/2)+(g*exp(-A*lag)*h(u-lag) if u > lag else 0.)
        end = value(1.)
        assert abs(end-.9) > 1e-8
        if end > .9:
            assert value(.04) < .9 and g*A/4 > .45
            lo, hi = max(lag, .04), 1.
            for _ in range(50):
                mid = (lo+hi)/2
                if value(mid) < .9:
                    lo = mid
                else:
                    hi = mid
            self.left = 0.
            self.fire = t+hi
            self.open = self.fire+1+Q/self.b
            assert self.open > t+1.25
            self.dates.append(self.fire)
            return self.fire
        # The derivative times exp(u/2) decreases after admission.
        if lag < 1 and g*A/4 <= end/2:
            assert all(x*exp(-k/64)+g*h((k+1)/32) < .9 for k in range(32)), (x,g,lag)
        self.left = end
        if lag < 1.25:
            dose = .8*(exp(-E*max(0., lag-1.10))-.25)
            for k in ports:
                self.g[k] = min(4., self.g[k]*exp(dose))
        return None


def node(c):
    c.edges.append([])
    return len(c.edges)-1


def build():
    c = Circuit()
    x = 0
    heads = [c.wire(x) for _ in range(2)]
    arms = [c.line(y, 5) for y in heads]
    reader = node(c)
    for arm, k in zip(arms, (0, 2)):
        c.wire(arm[-1], reader, (k,))
    roots = {}
    for before in BITS:
        ring = c.line(node(c), 58)
        c.wire(ring[-1], ring[0])
        for tap in (ring[0], ring[25]):
            c.wire(tap, x)
            echo = c.line(tap, 2 if before else 3)[-1]
            for i in ([x] if before else heads):
                c.wire(echo, i, MID)
        # Both sets of roots use identical lead-ins. Only one root fires.
        lead = c.line(node(c), 29)
        c.wire(lead[-1], ring[0])
        for clock, left, right, u, v, p, q in product(BITS, repeat=7):
            if left == right and u != v:
                continue  # scope of the family, not a run-time gate
            key = clock, left, right, u, v, p, q
            root = node(c)
            roots[before,key] = root
            c.wire(root, lead[0])
            c.wire(root, ring[0], OPTIONS[clock])
            for arm, fast, end in zip(arms, (left,right), (u,v)):
                if fast:
                    for dst in arm[1:5]:
                        c.wire(root, dst, MID)
                c.wire(root, arm[5], OPTIONS[end])
            pre = tuple(k for k, yes in [(0,p),(2,q)] if yes)
            if pre:
                c.wire(root, reader, pre)
    return c.freeze(), roots, (x, heads, arms, reader)


def run(graph, root, stop):
    cells = [Cell() for _ in graph]
    todo = [(0.,root,ALL)]
    while todo:
        t, i, ports = heappop(todo)
        if t >= stop:
            break
        # Ties in this graph arise only from identical histories and have
        # identical floating point operation sequences.
        batch = list(ports)
        while todo and todo[0][:2] == (t,i):
            batch.extend(heappop(todo)[2])
        fire = cells[i].read(t,batch)
        if fire is not None:
            for dst, mask in graph[i]:
                heappush(todo, (fire,dst,mask))
    return cells


def stress():
    # Separate input test of the comparison cell, outside the graph.
    # Repeated endpoint cases, alternating extremes and reversal.
    cases = 0
    for p,q,leader,pattern,duration in product(BITS,BITS,BITS,range(3),BITS):
        cell = Cell()
        early = 2*leader
        late = 2-early
        pre = [k for k, yes in [(0,p),(2,q)] if yes]
        if pre:
            assert cell.read(0.,pre) is None
        t = 20.
        for n in range(38):
            separation = (1.29,1.46,1.29 if n%2 else 1.46)[pattern]
            first, last = (early,late) if n < 36 else (late,early)
            cell.read(t,[first])
            cell.read(t+separation,[last])
            if n == 35:
                assert cell.g[late] == 4 and abs(cell.g[early]-.3*exp(1.8)) < 1e-10
            t += 16 if not duration else 16+(n*7)%13
        assert cell.g[0] == cell.g[2] == 4
        cases += 1
    print(cases, "separate input tests, stable order for 36 pairs then two pairs in reverse order.")
    print("Both gains capped after the two opposite pairs.")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    graph, roots, (x, heads, arms, reader) = build()
    keys = [k for before,k in roots if before]
    assert len(roots) == 192 and len(keys) == 96
    cases = {"left":0,"right":0,"tie":0}
    leads, differences = [], []
    signatures = set()
    for k in keys:
        _, l, r, *_ = k
        expected = "left" if l > r else ("right" if l < r else "tie")
        a, b = [run(graph, roots[t,k], 940.) for t in BITS]
        for i in [*heads, *arms[0][1:], *arms[1][1:], reader]:
            ta, tb = a[i].dates, b[i].dates
            assert len(ta) == len(tb) and len(ta) >= 40
            assert max(abs(u-v) for u,v in zip(ta,tb)) < 1e-9
        for n in range(13, 43):
            u,v = a[x].dates, b[x].dates
            delta = abs((u[n+1]-u[n])-(v[n+1]-v[n]))
            assert delta > .00006
            differences.append(delta)
        for state in (a,b):
            first, second = [state[arm[-1]].dates[:44] for arm in arms]
            assert len(first) == len(second) == 44
            dates = [min(u,v) for u,v in zip(first,second)]
            assert min(y-x for x,y in zip(dates, dates[1:])) > 16
            for u,v in zip(first,second):
                if l == r:
                    assert u == v
                else:
                    assert 1.29 < abs(u-v) < 1.46 and (u < v) == (l > r)
                    leads.append(abs(u-v))
            detector = state[reader]
            left, _, right = detector.g
            assert (left == 4.) == (expected == "right")
            assert (right == 4.) == (expected == "left")
            if expected != "tie":
                assert abs(min(left,right)-.3*exp(1.8)) < 1e-10
            cases[expected] += 1
        signatures.add((k[0],expected))
    assert len(signatures) == 6
    print(len(graph), "cells,", len(roots), "launch sites on one fixed graph.")
    print("Both visible trains, all arm outputs and reader firings agree for 96 pairs.")
    print("At least 40 events per checked train. First 44 arm pairs checked for order.")
    print("Minimum hidden gap discrepancy over indices 13 through 42: %.9f" % min(differences))
    print("Lead range when unequal: %.9f to %.9f" % (min(leads),max(leads)))
    print("Correct final records", cases)
    print("The late port reaches 4, the early port %.9f." % (.3*exp(1.8)))


if __name__ == "__main__":
    main()
    stress()
