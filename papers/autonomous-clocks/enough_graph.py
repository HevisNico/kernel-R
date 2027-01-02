"""Fixed wiring and interventions for enough.tex. Python 3.10+.

This floating-point check uses no return maps, thresholds on precision
or times from enough.py. Each cell proposes a FIRE from its inputs.
The only external event in an intact replay is a triplet at one root.
The supported input patterns have explicit checks, not a general solver.
"""
from copy import deepcopy
from heapq import heappop, heappush
from math import exp, expm1, log
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("ranging.py")))
Circuit, h, ALL, MID, LEFT, RIGHT = (lib[k] for k in
                                    ("Circuit","h","ALL","MID","LEFT","RIGHT"))
LM, LR = (0,1), (0,2)
a,Q,M = log(4),log(2.5),log(1.25)/.02
keys = (0,1,3)
D = 4


def crossing(f,lo,hi):
    assert f(lo) < .9 < f(hi)
    for _ in range(50):
        t = (lo+hi)/2
        if f(t)<.9:
            lo=t
        else:
            hi=t
    return hi


tau = crossing(lambda u:1.8*h(u),0.,1.)


class Cell:
    def __init__(self):
        self.g = [.3,1.2,.3]
        self.b = .08
        self.last = self.fire = self.open = -100.
        self.slot = [-100.]*3
        self.left = 0.
        self.dates = []

    def sensor(self,t,ports):
        for i in ports:
            assert t-self.slot[i]>1.25
            self.slot[i] = t

    def mark(self,t,k):
        assert self.open>t+.04
        if self.b==1.1:
            return
        c = min(.1*k,1.1-self.b)
        if t+.04<self.fire+1:
            self.open = self.fire+1+Q/(self.b+c)
        else:
            assert t+.02>self.fire+1
            w = -log(1-2*c/k)/M
            mean = .02+1/M-w/expm1(M*w)
            self.open = (self.b*self.open+c*(t+mean))/(self.b+c)
        self.b += c
        assert self.open>t+.04

    def read(self,t,ports):
        self.sensor(t,ports)
        assert t>self.fire and self.last<t
        if self.left:
            assert t>self.last+1  # expired silent contact
        x = self.left*exp((1+self.last-t)/2)
        self.last = t
        gain = sum(self.g[i] for i in ports)
        lag = 0.
        if self.open>t:
            assert x==0
            self.mark(t,len(ports))
            lag = self.open-t
        def value(u):
            return x*exp(-u/2)+(gain*exp(-a*lag)*h(u-lag) if u>lag else 0.)
        end = value(1.)
        assert abs(end-.9)>1e-9
        if end>.9:
            assert gain*a/4>.45
            u = tau if ports==ALL and not x and not lag and self.g==[.3,1.2,.3] else crossing(value,max(.04,lag),1.)
            self.fire = t+u
            self.open = self.fire+1+Q/self.b
            self.left = 0.
            return self.fire
        if x and end/2 >= gain*a/4:
            # Possible interior maximum of a weak contact on a tail.
            assert all(x*exp(-i/512)+gain*h((i+1)/256)<.9 for i in range(256))
        self.left = end
        if lag<1.25:
            dose = .8*(exp(-a*max(0.,lag-1.10)/.15)-.25)
            for i in ports:
                self.g[i] = min(4.,self.g[i]*exp(dose))
        return None


class Gate(Cell):
    """One M primer. A right contact can advance the tentative LM FIRE."""
    def value(self,u):
        return self.residue*exp(-u/2)+self.gain*h(u)

    def read(self,t,ports):
        if ports==MID:
            assert self.last<0
            return super().read(t,ports)
        self.sensor(t,ports)
        if ports in (LM,LEFT):
            assert t>self.open and self.last>=0
            self.residue = self.left*exp((1+self.last-t)/2)
            self.left = 0.
            self.base = t
            self.gain = sum(self.g[i] for i in ports)
            if ports==LEFT:
                # One diagnostic drops M. Stop before the next lap.
                assert self.residue==0 and (self.gain+self.g[2])*h(1)<.9
                return None
            self.fire = t+crossing(self.value,.04,1.)
            self.open = self.fire+1+Q/self.b
            return self.fire
        assert ports==RIGHT
        if self.gain<1:
            return None
        assert self.base+.04<t<=self.fire
        if t==self.fire:
            self.mark(t,1)
            return None
        age = t-self.base
        u = crossing(lambda r:self.value(age+r)+self.g[2]*h(r),0.,self.fire-t)
        self.fire = t+u
        # The main FIRE can fall inside the right MARK on early laps.
        if u<.04:
            delta = .5*(exp(-M*max(0.,u-.02))-.8)
            self.b = min(1.1,self.b+delta)
        self.open = self.fire+1+Q/self.b
        assert self.open>t+1.25
        return self.fire


def node(c):
    c.edges.append([])
    return len(c.edges)-1


def build():
    c = Circuit()
    roots = {8:0,5:node(c)}
    lead = c.line(node(c),7)
    for r in roots.values():
        c.wire(r,lead[0])
    short = c.line(roots[5],3)[-1]
    ec,ea = [c.wire(lead[-1]) for _ in range(2)]
    c.wire(lead[1],ec,LR)
    c.wire(roots[8],ea,LEFT)
    c.wire(short,ea,LEFT)
    rings = []
    paths = []
    for src,n in ((ec,1),(ea,4)):
        hub = c.wire(src)
        tap = c.line(hub,2)[-1]
        c.wire(tap,hub,MID)
        gates = [c.wire(tap,ports=LM) for _ in range(n)]
        for i in gates:
            c.wire(src,i,MID)
        for i,j in zip(gates,gates[1:]):
            c.wire(i,j,RIGHT)
        path = c.line(gates[-1],17)
        c.wire(path[-1],hub)
        paths.append(path)
        rings.append((hub,tap,gates))
    test = rings[0][2][0]
    c.wire(test,rings[1][2][0],RIGHT)
    readers = {i:c.wire(rings[1][0],ports=LM) for i in keys}
    followers = {i:c.wire(readers[i]) for i in keys}
    for i in keys:
        c.wire(test,readers[i],RIGHT)
    for r in roots.values():
        for i in (1,3):
            c.wire(r,readers[i],LEFT)
    for p in (lead[1],lead[3]):
        c.wire(p,readers[3],LEFT)
    # K receives a copy of the test after two ordinary steps.
    # D receives A1's actual FIRE on LM and K on the right.
    later = c.wire(paths[0][2],ports=LM)
    c.wire(ec,later,MID)
    readers[D] = c.wire(rings[1][2][0],ports=LM)
    c.wire(later,readers[D],RIGHT)
    followers[D] = c.wire(readers[D])
    graph = c.freeze()
    assert len(graph)==69
    for i in readers:
        assert graph[readers[i]]==((followers[i],ALL),) and not graph[followers[i]]
    return graph,roots,rings,readers,followers


class Run:
    def __init__(self,mode):
        self.graph,roots,self.rings,self.H,self.F = build()
        self.test = self.rings[0][2][0]
        self.hub,self.tap,self.bank = self.rings[1]
        self.cells = [Cell() for _ in self.graph]
        for _,_,gates in self.rings:
            for i in gates:
                self.cells[i] = Gate()
        self.todo = []
        self.count = 0
        self.deliver(0.,roots[mode],ALL)

    def deliver(self,t,i,mask):
        f = self.cells[i].read(t,mask)
        if f is not None:
            heappush(self.todo,(f,i))

    def peek(self):
        while self.todo:
            t,i = self.todo[0]
            if t==self.cells[i].fire:
                return t,i
            heappop(self.todo)
        raise AssertionError("Unexpected silence")

    def step(self,drop=None):
        t,i = self.peek()
        heappop(self.todo)
        self.cells[i].dates.append(t)
        self.count += 1
        for dst,mask in self.graph[i]:
            if drop is not None and dst==drop[0]:
                assert drop[1] in mask
                mask = tuple(k for k in mask if k!=drop[1])
                drop = None
            if mask:
                self.deliver(t,dst,mask)
        assert drop is None

    def before(self,src):
        while self.peek()[1]!=src:
            self.step()
        return self.peek()[0]

    def observe(self,drop=None,omit_k=False):
        t = self.before(self.test)
        a1 = self.cells[self.bank[0]]
        deficit = .9-a1.value(t-a1.base)
        count = self.count
        self.step(drop)
        # Window used only by the audit. It feeds no events to the graph.
        while self.peek()[0]<t+4:
            src = self.peek()[1]
            if omit_k and (self.H[D],RIGHT) in self.graph[src]:
                self.step((self.H[D],2))
                omit_k = False
            else:
                self.step()
        assert not omit_k
        def fired(i,j):
            # For D both pulses lie after the reference test. For
            # H0, H1, H3 the ordinary pulse precedes the test.
            dates = self.cells[j].dates
            multiplicity = 2 if i==D else 1
            return len(dates)>=multiplicity and dates[-multiplicity]>t
        return t,count,deficit,{i:(fired(i,self.H[i]),fired(i,self.F[i]),self.cells[self.F[i]].b)
                               for i in self.H}


def check_pair(base,i,first,joint):
    # At the test immediately preceding the first doublet, copy all
    # state, pending events and wiring. Omit only the reader's R input.
    cut = deepcopy(base)
    previous = cut.observe(omit_k=True) if i==D else cut.observe((cut.H[i],2))
    t1,_,d1,now = cut.observe()
    t2,_,d2,later = cut.observe()
    assert not previous[3][i][0] and not now[i][0] and later[i][0]
    assert d2<d1 and abs(later[i][2]-.38)<1e-10
    # Continue both histories independently past the first common
    # doublet. The comparison never inserts an event into either run.
    altered = {first:now[i],first+1:later[i]}
    times = {}
    for n in range(first+2,joint+3):
        altered[n] = cut.observe()[3][i]
        if n>=joint:
            times[n] = [cut.cells[j].dates[-2:] for j in (cut.H[i],cut.F[i])]
    return t1,d1,d2,altered,times


def blind(base,i):
    # Change A1 alone by removing the middle background component.
    trial = deepcopy(base)
    trial.before(trial.tap)
    trial.step((trial.bank[0],1))
    t,_,d,read = trial.observe()
    assert d>.732 and read[i][0] and trial.cells[trial.bank[0]].dates[-1]<t-5
    return d


def replay(mode):
    run = Run(mode)
    first = {8:{3:277,0:724,D:593},5:{3:122,0:570,D:439}}[mode]
    stable = {8:{3:289,0:756,D:625},5:{3:136,0:602,D:471}}[mode]
    joint = {8:{3:290,0:757,D:626},5:{3:136,0:603,D:472}}[mode]
    pairs = {}
    recalls = {i:[] for i in run.H}
    print(f"Start {mode}, 69 cells, one triplet.")
    for n in range(801):
        for i in first:
            if n==first[i]-1:
                pairs[i] = check_pair(run,i,first[i],joint[i])
            if i!=D and n==first[i]:
                changed = blind(run,i)
        if n==first[D]:
            run.before(run.test)
            missed = deepcopy(run)
            tm,cm,dm,obs = missed.observe((missed.bank[0],2))
        t,count,d,report = run.observe()
        for i,(response,follower,b) in report.items():
            if response:
                recalls[i].append(n)
            m = len(recalls[i])
            assert abs(b-(.08+.3*min(3,m)))<1e-10
            assert follower==(response and m>=3)
            if i==1:
                assert not response
                continue
            assert response==(n>=stable[i] or (n>=first[i] and (n-first[i])%2==0))
            if first[i]<=n<=joint[i]+2:
                altered = pairs[i][3][n]
                assert (response!=altered[0])==(n<joint[i])
                assert (follower!=altered[1])==(first[i]+4<=n<joint[i])
                if n>=joint[i]:
                    assert response and follower
                    dates = [run.cells[j].dates[-2:] for j in (run.H[i],run.F[i])]
                    for x,y in zip(dates,pairs[i][4][n]):
                        assert (x==y)==(n>joint[i])
                    if n==joint[i]+1:
                        name = "D" if i==D else f"H{i}"
                        print(f"{name} opposite through {n-2}, both double at {n-1}, "
                              f"same reader and follower dates from {n}.")
            if i==D:
                if n==first[i]:
                    assert (t,d)==pairs[i][:2]
                    on = run.cells[run.bank[0]].dates[-1]-t
                    off = missed.cells[missed.bank[0]].dates[-1]-t
                    assert (t,count,d)==(tm,cm,dm) and 0<on<off
                    assert not obs[D][0] and obs[D][2]==.08
                    assert all(obs[j]==report[j] for j in keys)
                    assert len(missed.cells[missed.H[D]].dates)==n
                    print(f"D lap {n}  test {t:.7f}  prior FIREs {count}  deficit {d:.7f}  b {b:.2f}")
                    print(f"A1 after {on:.8f} with contact, {off:.8f} without. D double vs single, same initial charge.")
                if n==first[i]+1:
                    assert d==pairs[i][2] and not response
                    print(f"D next deficit {d:.7f}. Intact 10, omit previous silent R 01.")
                if n==first[i]+4:
                    assert follower and m==3
                    print(f"D follower first copied doublet on lap {n}, b {b:.2f}.")
                continue
            if n==first[i]:
                assert (t,d)==pairs[i][:2]
                for j in (0,1,2,3):
                    assert t<run.cells[run.bank[j]].dates[-1]<t+.12
                print(f"H{i} lap {n}  test {t:.7f}  prior FIREs {count}  deficit {d:.7f}  b {b:.2f}")
                print(f"Remove A1 background M: deficit {changed:.7f}, A1 silent, same H{i} response.")
            if n==first[i]+1:
                assert d==pairs[i][2] and not response
                print(f"H{i} next deficit {d:.7f}. Intact 10, omit previous silent R 01.")
            if n==first[i]+4:
                assert follower and m==3
                print(f"F{i} first copied doublet on lap {n}, b {b:.2f}.")
    assert not recalls[1]
    print("801 laps, H1 never doubles. Every reader and follower pattern checked.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    for mode in (8,5):
        replay(mode)
