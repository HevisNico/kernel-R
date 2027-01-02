"""Chronological replay for again.tex. Python 3.10+ and local ranging.py.

Independent of again.py. Every site is a nominal cell. The queue contains
only proposed firings, including that of the root after a single triplet.
The trial index is used for reporting and diagnostic omissions only.
"""
from heapq import heappop, heappush
from math import exp, expm1, log, inf
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("ranging.py")))
Circuit,ALL,L,M,R = (lib[k] for k in ("Circuit","ALL","LEFT","MID","RIGHT"))
a,Q,mark,error = log(4),log(2.5),log(1.25)/.02,log(4)/.15
H = a/(a-.5)


def response(x,g,t):
    return (x+g*H)*exp(-t/2)-g*H*exp(-a*t)


def crossing(x,g,length):
    lo,hi = 0.,length
    assert x < .9 and response(x,g,hi) >= .9
    for _ in range(49):
        mid = (lo+hi)/2
        if response(x,g,mid)<.9:
            lo = mid
        else:
            hi = mid
    return hi


def protect(d,b,fast,remaining,rate):
    # During this segment the combined MARK drive is rate*exp(-mark*t).
    # w is the time to the cap, clipped to this segment.
    w = d
    if rate and rate/mark*(-expm1(-mark*d)) >= 1.1-b:
        w = -log(1-(1.1-b)*mark/rate)/mark

    def integral(t):
        j = min(t,w)
        return b*j+rate/mark*(j+expm1(-mark*j)/mark)+1.1*(t-j)

    used = d
    if not fast:
        if integral(d) < remaining:
            remaining -= integral(d)
        else:
            if rate:
                left,right = 0.,d
                for _ in range(50):
                    mid = (left+right)/2
                    if integral(mid) < remaining:
                        left = mid
                    else:
                        right = mid
                used = right
            else:
                used = remaining/b
            remaining = 0.
    b = 1.1 if used>w else min(1.1,b-rate/mark*expm1(-mark*used))
    return used,b,remaining


class Cell:
    def __init__(self):
        self.x = self.t = self.fast_end = self.need = 0.
        self.b = .08
        self.g = [.3,1.2,.3]
        self.raw = [-100.]*3
        self.edges = set()
        self.prediction = inf
        self.dates = []

    def advance(self,until,predict=False):
        # Split at sensor transitions, raw expiries and the end of FAST.
        # Only the forecast is speculative. It is replaced at every input.
        x,b,need,t = self.x,self.b,self.need,self.t
        dz = [0.]*3
        for end in sorted({v for v in self.edges if v<=until}|{until}):
            if end<=t:
                continue
            centre = (t+end)/2
            if need>0:
                rate = 0.
                if b<1.1:
                    rate = sum(.5*mark*exp(-mark*(t-v-.02)) for v in self.raw
                               if .02 < centre-v < .04)
                used,b,need = protect(end-t,b,t<self.fast_end,need,rate)
                t += used
                if end-t < 1e-11:
                    t = end
                    continue
                assert not need
            span = end-t
            mid = (end+t)/2
            g = sum(v*exp(-a*(t-start)) for start,v in zip(self.raw,self.g)
                    if mid-start<1)
            y = response(x,g,span)
            if predict and y>=.9:
                return t+crossing(x,g,span)
            if predict and g and g*a*exp(-a*span)<y/2 and g*a>x/2:
                peak = log(2*a*g*H/(x+g*H))/(a-.5)
                assert response(x,g,peak)<.9-1e-10
            if not predict:
                for i,start in enumerate(self.raw):
                    if 1.10<mid-start<1.25:
                        dz[i] -= .8*exp(-error*(t-start-1.10))*expm1(-error*span)
            x,t = y,end
        if predict:
            return inf
        self.edges = {v for v in self.edges if v>until}
        self.x,self.b,self.need,self.t = x,b,need,until
        self.g = [min(4.,v*exp(z)) for v,z in zip(self.g,dz)]

    def receive(self,t,ports):
        self.advance(t)
        assert self.x<.9
        for port in ports:
            assert t-self.raw[port]>1.25
            self.raw[port] = t
        self.edges.update(t+dt for dt in (.02,.04,1.,1.10,1.25))
        self.prediction = self.advance(t+1.,True)
        return self.prediction

    def emit(self,t):
        self.advance(t)
        assert abs(self.x-.9)<1e-8 and not self.need
        self.x,self.need,self.fast_end = 0.,Q,t+1.
        self.edges.add(self.fast_end)
        self.dates.append(t)
        self.prediction = inf


def wiring(size):
    assert size>=20 and size%5==0
    graph = Circuit()
    path = graph.line(0,size-1)
    graph.wire(path[-1],0)
    reader = graph.wire(0,ports=L)
    for i in path[5::5]:
        graph.wire(i,reader,L)
    for i in path[2::5]:
        graph.wire(i,reader,M)
    chain = graph.line(reader,6)
    graph.wire(chain[-1],reader,R)
    assert len(graph.edges)==size+7
    return graph.freeze(),chain


def replay(size,stop,mode="intact",test=38):
    graph,chain = wiring(size)
    cells = [Cell() for _ in graph]
    todo = []
    def deliver(t,dst,ports):
        f = cells[dst].receive(t,ports)
        if f<inf:
            heappush(todo,(f,dst))

    deliver(0.,0,ALL)
    n = -1
    trials,events,losses = [],[],[]
    while todo:
        t,src = heappop(todo)
        c = cells[src]
        if c.prediction!=t:
            continue
        if src<size and src%5==0:
            n += 1
            if n==stop:
                break
            trials.append(t)
            events.append([[] for _ in chain])
        c.emit(t)
        if src>=size:
            events[n][src-size].append(t-trials[n])
        for dst,ports in graph[src]:
            if src==chain[-1]:
                ordinal = len(events[n][-1])
                drop = ((mode=="cut" and n>=test) or
                        (mode=="first" and (n,ordinal)==(test,1)) or
                        (mode=="second" and (n,ordinal)==(test,2)) or
                        (mode=="single" and (n,ordinal)==(test+1,1)))
                if drop:
                    losses.append((n,ordinal))
                    continue
            deliver(t,dst,ports)
    assert n==stop and len(trials)==stop
    if mode=="cut":
        assert len(losses)==sum(len(row[-1]) for row in events[test:])>0
    elif mode=="intact":
        assert not losses
    else:
        assert losses==[{"first":(test,1),"second":(test,2),"single":(test+1,1)}[mode]]
    return trials,events,[cells[i] for i in chain]


def verify(size,n,mode="intact",test=38):
    times,events,cells = replay(size,n,mode,test)
    pattern = {"intact":"21","first":"12","second":"211",
               "single":"21","cut":"1"}[mode]
    start = test+8 if mode=="second" else test
    for j,row in enumerate(events):
        if j<test:
            count = 0 if j in (0,2) else 2 if j in (14,18,21) or (j>=24 and j%2==0) else 1
        elif j<start:
            count = int("21221211"[j-test])
        else:
            count = int(pattern[(j-start)%len(pattern)])
        assert len(row[0])==count
        if j>=test+8:
            assert all(len(site)==count for site in row)
            if mode=="second" and count==2:
                assert .07230<row[0][0]<.07323 and 2.3108<row[0][1]<2.3127
            elif count==2:
                assert .103<row[0][0]<.107 and 2.1927<row[0][1]<2.1979
        if mode=="intact" and j>=38 and j%2==0:
            assert .104550099 < row[0][0] < .104550101
    assert cells[0].g==[4.]*3 and all(abs(c.b-1.1)<1e-9 for c in cells)
    for i,c in enumerate(cells[1:],1):
        times_learned = 2 if i>=4 or (i==1 and mode=="second") else 1
        assert all(abs(g-x*exp(.6*times_learned))<1e-8
                   for g,x in zip(c.g,(.3,1.2,.3)))
    counts = "".join(str(len(row[0])) for row in events)
    print(f"{size+7:2} cells  {mode:6}  from {test}  {counts[test:test+20]}"
          f"  F1 triplet gain {sum(cells[1].g):.8f}")
    for i,row in enumerate(events[-len(pattern):],n-len(pattern)):
        print(f"  {i:4}  D"," ".join(f"{t:.7f}" for t in row[0]),
              " F6"," ".join(f"{t:.7f}" for t in row[-1]))
    return times,events


def main():
    n = 600
    print("One launch. All cells use the same equations. Times relative to L.")
    base,reference = verify(20,n)
    for mode in ("first","second","single","cut"):
        times,events = verify(20,n,mode)
        assert times==base and events[:38]==reference[:38]
        if mode=="second":
            assert events[38]==reference[38]
            print("  Trial 39, D with and without the late return",
                  f"{reference[39][0][0]:.8f}",f"{events[39][0][0]:.8f}")
        if mode=="single":
            assert events[:40]==reference[:40]
    times,events = verify(25,n)
    assert times==base and events==reference
    print("Twenty and twenty-five source cells. Identical trial and loop dates.")
    for mode in ("first","second","single","cut"):
        times,_ = verify(25,n,mode,100)
        assert times==base
    print("All five histories on each graph checked for 600 trials.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    main()
