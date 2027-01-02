"""One launch, fixed wiring and a single missing delivery in margin.tex.

Python 3.10+, standard library. Floating point replay independent of the
return maps and intervals in margin.py. A cell of the four-stage bank
posts a tentative FIRE. A right input can advance it. The heap invalidates
the old proposal. The hubs and start terminals use invariant_graph.Cell.
"""
from copy import deepcopy
from heapq import heappop, heappush
from math import exp, log, expm1
from pathlib import Path
from runpy import run_path

sim = run_path(str(Path(__file__).with_name("invariant_graph.py")))
Cell, Circuit, ALL, MID, h = (sim[k] for k in ("Cell","Circuit","ALL","MID","h"))
LEFT, BOTH, RIGHT = (0,), (0,1), (2,)
Q = log(2.5)


class Relay:
    """Triplet-only wiring. The first relay after B can get one extra triplet."""
    latency = Cell().read(0.,ALL)

    def __init__(self):
        self.open = self.last = self.fire = -100.
        self.b = .08

    def read(self,t,ports):
        assert ports == ALL and t-self.last > 1.25 and self.b == .08
        self.last = t
        if t > self.open:
            self.fire = t+self.latency
            self.open = self.fire+1+Q/self.b
            return self.fire
        # Three simultaneous protected MARKs in SLOW, no clipping.
        rate = log(1.25)/.02
        mean = .02+1/rate-.02/expm1(rate*.02)
        assert t > self.fire+1
        self.open = (self.b*self.open+.3*(t+mean))/.38
        self.b = .38
        assert self.open > t+1.25
        return None


class Gate:
    """One silent M, then repeated LM and at most one R in each round."""
    def __init__(self):
        self.pre = self.base = self.fire = self.right = -100.
        self.dates = []
        self.b = .08
        self.open = -100.
        self.g = [.3,1.2,.3]

    def value(self,u):
        return self.residue*exp(-u/2)+sum(self.g[:2])*h(u)

    def read(self,t,ports):
        if ports == MID:
            assert self.pre < 0 and not self.dates and 1.2*h(1) < .9
            self.pre = t
            return None
        if ports == BOTH:
            # MARK ends before FIRE. ERROR comes entirely under protection.
            assert self.pre >= 0 and t-self.pre > 1.25
            assert t-self.base > 1.25 and t-self.right > 1.25 and t > self.open
            if not self.dates:
                self.residue = 1.2*h(1)*exp((1+self.pre-t)/2)
                self.g[1] *= exp(.6)
            else:
                self.residue = 0.
            self.base = t
            lo,hi = .04,1.
            assert self.value(lo) < .9 < self.value(hi)
            for _ in range(50):
                mid = (lo+hi)/2
                if self.value(mid) < .9:
                    lo = mid
                else:
                    hi = mid
            self.natural = self.fire = t+hi
            self.open = self.fire+1+Q/self.b
            return self.fire
        assert ports == RIGHT and self.right < self.base
        assert abs(self.natural-t) < .02 and t-self.right > 1.25
        self.right = t
        # The right MARK is wholly protected even at a tie or a late arrival.
        self.b = min(self.b+.1,1.1)
        if t < self.natural:
            assert self.fire == self.natural
            age = t-self.base
            lo,hi = 0.,self.natural-t
            fn = lambda s: self.value(age+s)+self.g[2]*h(s)
            assert fn(lo) < .9 < fn(hi)
            for _ in range(50):
                mid = (lo+hi)/2
                if fn(mid) < .9:
                    lo = mid
                else:
                    hi = mid
            self.fire = t+hi
            assert t < self.fire < self.natural
        self.open = self.fire+1+Q/self.b
        assert self.open > self.base+1.25 and self.open > t+1.25
        return self.fire if t < self.natural else None


def build(cross):
    c = Circuit()
    lead = c.line(0,9)
    early, late = [c.wire(lead[-1]) for _ in range(2)]
    c.wire(lead[2],early,LEFT)
    c.wire(lead[1],late,LEFT)
    rings = []
    for seed,n in ((early,1),(late,4),(late,4)):
        hub = c.wire(seed)
        arm = c.line(hub,2)
        gates = [c.wire(arm[-1],ports=BOTH) for _ in range(n)]
        for p in gates:
            c.wire(seed,p,MID)
        for i,j in zip(gates,gates[1:]):
            c.wire(i,j,RIGHT)
        end = c.line(gates[-1],17)[-1]
        c.wire(end,hub)
        rings.append((arm,gates))
    for k,j in enumerate((0,2,1) if cross else (0,1,2)):
        c.wire(rings[k][0][-1],rings[j][0][0],MID)
    for _,gates in rings[1:]:
        c.wire(rings[0][1][0],gates[0],RIGHT)
    graph = c.freeze()
    assert len(graph) == 81 and sum(len(row) for row in graph) == 105
    for _,gates in rings[1:]:
        for i,j in zip(gates,gates[1:]):
            assert graph[i] == ((j,RIGHT),)
    return graph,rings


class Run:
    def __init__(self,cross):
        self.graph,self.rings = build(cross)
        self.cells = [Relay() for _ in self.graph]
        for row in self.graph:
            for i,mask in row:
                if mask != ALL:
                    self.cells[i] = Cell()
        for _,gates in self.rings:
            for i in gates:
                self.cells[i] = Gate()
        self.todo = []
        self.times = []
        self.count = 0
        self.extra = None
        self.cut = False
        self.deliver(0.,0,ALL)

    def deliver(self,t,i,mask):
        f = self.cells[i].read(t,mask)
        if f is not None:
            heappush(self.todo,(f,i))

    def peek(self):
        while self.todo:
            t,i = self.todo[0]
            if t == self.cells[i].fire:
                return t,i
            heappop(self.todo)  # discard superseded proposals
        raise AssertionError("Unexpected silence")

    def step(self,omit=False):
        self.peek()
        t,i = heappop(self.todo)
        cell = self.cells[i]
        if isinstance(cell,Gate):
            cell.dates.append(t)
        if i == self.rings[0][1][0]:
            assert self.cut or self.count == 21+69*len(self.times)
            self.times.append(t)
        elif i == self.rings[2][0][0] and len(cell.dates)>1:
            if t-cell.dates[-2] < 3:
                self.extra = t
        self.count += 1
        for dst,mask in self.graph[i]:
            if omit and dst == self.rings[1][1][0]:
                assert mask == RIGHT and i == self.rings[0][1][0]
                self.cut = True
                omit = False
            else:
                self.deliver(t,dst,mask)
        assert not omit
        return t

    def before(self,n):
        while True:
            t,i = self.peek()
            if i == self.rings[0][1][0] and len(self.times) == n:
                assert t == self.cells[i].fire and (self.cut or self.count == 21+69*n)
                return t
            self.step()

    def until(self,t):
        while self.peek()[0] < t:
            self.step()

    def separation(self,n):
        x,y = (self.cells[a[0]].dates[n] for a,_ in self.rings[1:])
        return x-y


def experiment(n,cross=True,limit=None):
    on = Run(cross)
    t = on.before(n)
    off = deepcopy(on)  # includes all scheduled events and local states
    bank = on.rings[1][1]
    a = on.cells[bank[0]]
    deficit = .9-a.value(t-a.base)
    sent,other = on.step(),off.step(omit=True)
    assert sent == other == t
    on.until(t+.1)
    off.until(t+.1)
    hits = [on.cells[i].dates[n] for i in bank]
    tied = [off.cells[i].dates[n] for i in bank]
    assert all(x < y for x,y in zip([t]+hits,hits+tied[:1]))
    assert len(set(tied)) == 1
    assert deficit > 0
    if n == 11:
        assert .00954799 < deficit < .00968191
        assert .00588162 < hits[-1]-t < .00588521
    if n == 1000:
        assert .00170526 < deficit < .00175338
        assert .00105045 < hits[-1]-t < .00107746
    print(f"Test {n}, time {t:.9f}, prior FIREs {21+69*n}, deficit {deficit:.9E}")
    print("ON latencies"," ".join(f"{u-t:.9E}" for u in hits))
    print("OFF simultaneous at +%.9E, gate 4 advance %.9E" % (tied[0]-t,tied[0]-hits[-1]))
    initial,prev = None,None
    for k in range(1,1+(limit or 12000)):
        off.before(n+k)
        delta = off.separation(n+k)
        assert 0 < delta < .013
        if initial is None:
            initial = delta
        elif cross:
            assert 1.0026*prev < delta < 1.0052*prev
        else:
            assert delta < prev
        prev = delta
        off.step()
        # This window includes the entire echo, well before a main return.
        off.until(off.times[-1]+1.1)
        if off.extra is not None:
            assert cross
            break
    on.before(n+k)
    on.step()
    on.until(on.times[-1]+1.1)
    assert on.separation(n+k) == 0 and on.extra is None
    tap = off.rings[2][0][1]
    assert on.cells[tap].b == .08
    if cross:
        assert off.extra is not None
        assert abs(off.cells[tap].b-.38) < 1e-12
        assert len(off.cells[off.rings[2][0][0]].dates) == n+k+2
        print(f"Crossed: first gap {initial:.9E}, lap +{k}, gap {delta:.9E}")
        print("Extra B FIRE after %.9f, first B relay b: ON .08, OFF .38" % (off.extra-t))
    else:
        assert off.extra is None and off.cells[tap].b == .08 and k == limit
        print(f"Private: gap {initial:.9E} to {delta:.9E} at +{k}, no extra FIRE")
    return k


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    print("81 cells, one launch. One reference contact to A1 suppressed only in OFF.")
    for lap in (11,1000):
        k = experiment(lap)
        experiment(lap,False,k)
