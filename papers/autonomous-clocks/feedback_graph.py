"""Event replay of the feedback experiment. Python 3.10+ standard library.

Reuse the local cells and event queue of enough_graph.py. No reduction
to a return map. Only one external triplet. Omission sets are confined to
the audit, which deletes individual deliveries to K in copies of the run.
"""
from copy import deepcopy
from math import exp
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("enough_graph.py")))
Cell, Gate, Run, Circuit = (lib[k] for k in ("Cell","Gate","Run","Circuit"))
ALL, LEFT, MID, RIGHT, LM, LR = (lib[k] for k in ("ALL","LEFT","MID","RIGHT","LM","LR"))
crossing, h, a, Q = (lib[k] for k in ("crossing","h","a","Q"))


def tail(t):
    return h(min(t,1.))*exp(-max(0.,t-1)/2)


class Comparison(Cell):
    """K. Its right input may already be active at the LM arrival."""
    early = None

    def read(self,t,ports):
        if ports==LEFT:
            assert self.last<0
            result = super().read(t,ports)
            assert result is None
            return
        if ports==RIGHT:
            assert self.early is None and t>self.fire
            if t<self.open:
                # The late pulse marks during protection. It may also
                # leave a residue and expose all or part of ERROR.
                assert t>self.fire+1
                result = super().read(t,ports)
                assert result is None
                return
            self.sensor(t,ports)
            assert t>self.last+1.25
            assert self.left*exp((1+self.last-t)/2)+self.g[2]*h(1)<.9
            self.early = t
            return
        assert ports==LM
        if self.early is None:
            assert not self.dates  # Only on the first lap.
            return super().read(t,ports)
        self.sensor(t,ports)
        w = t-self.early
        assert .04<w<1 and t>self.open
        x = self.left*exp((1+self.last-t)/2)
        def value(u):
            return x*exp(-u/2)+sum(self.g[:2])*h(u)+self.g[2]*tail(w+u)
        assert value(.04)<.9<value(.73)
        u = crossing(value,.04,.73)
        y = w+u
        assert y<1.25
        if y>1.10:
            dose = .8*(1-exp(-a*(y-1.10)/.15))
            self.g[2] = min(4.,self.g[2]*exp(dose))
        self.early = None
        self.last = t
        self.left = 0.
        self.fire = t+u
        self.open = self.fire+1+Q/self.b
        return self.fire


class Loop(Run):
    def __init__(self):
        c = Circuit()
        line = c.line(0,8)
        ec,ea = [c.wire(line[-1]) for _ in range(2)]
        c.wire(line[2],ec,LR)
        c.wire(0,ea,LEFT)
        rings = []
        for src,size in ((ec,1),(ea,4)):
            hub = c.wire(src)
            tap = c.line(hub,2)[-1]
            c.wire(tap,hub,MID)
            gates = [c.wire(tap,ports=LM) for _ in range(size)]
            for gate in gates:
                c.wire(src,gate,MID)
            for i,j in zip(gates,gates[1:]):
                c.wire(i,j,RIGHT)
            path = c.line(gates[-1],19)
            c.wire(path[-1],hub)
            rings.append((gates,path))
        self.test = rings[0][0][0]
        self.a1 = rings[1][0][0]
        c.wire(self.test,self.a1,RIGHT)
        self.k = c.wire(ec,ports=LEFT)
        c.wire(rings[0][1][2],self.k,LM)
        self.d = c.wire(self.a1,ports=LM)
        c.wire(self.k,self.d,RIGHT)
        self.f = c.wire(self.d)
        c.wire(self.f,self.k,RIGHT)
        self.graph = c.freeze()
        assert len(self.graph)==63 and self.graph[self.f]==((self.k,RIGHT),)
        self.cells = [Cell() for _ in self.graph]
        for gates,_ in rings:
            for i in gates:
                self.cells[i] = Gate()
        self.cells[self.k] = Comparison()
        self.todo = []
        self.count = 0
        self.deliver(0.,0,ALL)

    def lap(self,omit=False):
        t = self.before(self.test)
        prior = self.count
        events = []
        # The window and the omission flag exist only in the audit.
        emits = 0
        while self.peek()[0]<t+4.5:
            when,src = self.peek()
            events.append((when,src))
            emits += int(src==self.f)
            drop = omit and src==self.f and emits==2
            self.step((self.k,2) if drop else None)
        assert not omit or emits==2
        k = self.cells[self.k]
        a1,reader,copy,ref = [[when-t for when,i in events if i==src]
                              for src in (self.a1,self.d,self.f,self.k)]
        assert len(a1)==len(ref)==1 and len(reader)<=2 and len(copy)<=2
        return (t,prior,a1,reader,copy,ref,k.b,k.g[2])


six = (13,64,66,68,70,71)
last = (1718,1676,1638,1602,1569,1537,1508)


def subsets():
    root = Loop()
    for _ in range(13):
        root.lap()
    traces = {}
    common = None
    for mask in range(64):
        losses = {n for i,n in enumerate(six) if (mask>>i)&1}
        k = len(losses)
        run = deepcopy(root)
        for n in range(13,79):
            obs = run.lap(n in losses)
            if n==71:
                assert abs(obs[-2]-(.68-.1*k))<1e-10
                now = [c.dates[:] for c in run.cells]
                if common is None:
                    common = now
                assert now==common
            if n>=72:
                assert (len(obs[3])==2)==(len(obs[4])==2)==(n<=71+k)
        sig = ([c.dates for c in run.cells],[(c.g,c.b) for c in run.cells])
        if k not in traces:
            traces[k] = sig
        assert sig==traces[k]
    assert len(traces)==7
    print("All 64 subsets: every FIRE identical through 71, seven classes through 78.")
    print("Every loss count k gives exactly k additional pairs on laps 72 to 77.")


def trial(m,losses,stop,extra,detail=()):
    run = Loop()
    hits,echoes = [],[]
    choices = set(losses)
    for n in range(stop+1):
        t,prior,a1,reader,copy,ref,b,g = run.lap(n in choices)
        assert (len(reader),len(copy)) in (((1,1),(2,1),(2,2)) if n else ((0,0),))
        if len(reader)==2:
            hits.append(n)
        if len(copy)==2:
            echoes.append(n)
        if n in detail:
            print(f"lap {n}  test {t:.7f}  prior {prior}  relay {a1[0]:.8f}"
                  f"  K {ref[0]:.8f}  D {len(reader)}  F {len(copy)}  b {b:.2f}  gain {g:.9f}")
    expected = [11,12,13,64,66,68,70]+list(range(71,m+1))+extra
    assert hits==expected and echoes==hits[2:]
    print(f"Sixth received {m}  pairs {len(hits)}  final observed {hits[-1]}"
          f"  through lap {stop}  gain {g:.9f}")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    print("63 cells, one launch. Intact graph.")
    trial(71,(),1750,[1718],(13,70,71,72,1718,1719))
    print("Single omission on lap 13.")
    trial(72,(13,),1750,[1676],(13,71,72,73,1676))
    subsets()
    for k in range(2,7):
        trial(71+k,six[:k],1750,[last[k]])
    print("Keep the first five. Suppress late returns from lap 71 until the indicated lap.")
    trial(208,range(71,208),4150,[4117],(208,209,4117))
    trial(209,range(71,209),4150,[],(209,210,4117))
    print("Omit every late return from 71. Continue all early deliveries.")
    pending = Loop()
    for lap in range(4151):
        row = pending.lap(lap>=71)
        if lap>=71:
            assert len(row[3])==len(row[4])==2 and abs(row[6]-.58)<1e-10
    print("Every lap from 71 through 4150 has both doublets. K recovery stays at .58.")
