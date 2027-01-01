"""An autonomous finite pulse circuit compiled before launch.

Python >=3.10, standard library. The event loop receives a frozen fan-out list,
a launch date and the local nominal R response. No map of sites, tick label,
counter, observer trajectory or target law enters run(). The audit is separate.
"""
from collections import defaultdict
from heapq import heappush, heappop
from itertools import product
from math import exp, log
from random import Random

ALPHA = log(4)
QUIET, WAVE, MARKER = range(3)
EAST, NORTH = range(2)
ROOT = ("root",)
PAIRS = tuple(z for z in product(range(3), repeat=2) if z != (MARKER,MARKER))


def h(t):
    return ALPHA/(ALPHA-.5)*(exp(-t*.5)-exp(-ALPHA*t))


def latency(gain, residual):
    """First upward crossing for a nominal READY pulse."""
    def value(x):
        return residual*exp(-x*.5) + gain*h(x)
    a, b = .25, .95
    assert value(a) < .9 < value(b)
    for _ in range(49):
        mid = (a+b)/2
        if value(mid) >= .9:
            b = mid
        else:
            a = mid
    return b


def middle(gap):
    assert gap > 7.999999
    # Charge left after the first silent pulse, decayed to second arrival.
    residual = 1.2*h(1)*exp(-.5*(gap-1))
    return latency(1.2*exp(.6), residual)


LAUNCH = latency(1.8, 0)  # nominal seed, all three raw ports together
STEP = 10 + middle(9)


def run(wires):
    """After one launch the only events are routed pulses and local firings."""
    first = {}
    fired = {ROOT: LAUNCH}
    pending = []
    for dst, delay in wires[ROOT]:
        heappush(pending, (LAUNCH+delay, dst))
    while pending:
        t, cell = heappop(pending)
        assert cell not in fired
        if cell not in first:
            # One silent response on the middle port, one full gain dose.
            first[cell] = t
            continue
        fire = t + middle(t-first[cell])
        fired[cell] = fire
        for dst, delay in wires[cell]:
            heappush(pending, (fire+delay,dst))
    return fired, len(first)


def field(n, p, q, seed, turn=None):
    """Freeze local contact types before the circuit is built."""
    rng = Random(seed)
    marks, turns = set(), {}
    for d in range(n+1):
        for i in range(d+1):
            site = i,d-i
            if rng.random() < p:
                marks.add(site)
            bias = q if turn is None or d < turn else 1-q
            turns[site] = EAST if rng.random() < bias else NORTH
    return marks, turns


def compile_wires(n, marks, turns, *, spread=True, jitter=0., seed=99, by_column=True):
    """Finite triangular patch. No external start event on the later banks.
    Each physical position has a stack of fresh banks. The old bank remains
    live and untagged. Only one gate at each marked contact can start a bank.
    """
    wiring = defaultdict(list)
    markers, ticks, records = set(), set(), {}
    rng = Random(seed)

    def wire(src, dst, delay):
        wiring[src].append((dst, delay+(rng.uniform(-jitter,jitter) if jitter else 0.)))

    def axis(src, i, j, k, direction, tag):
        # A boundary relay receives two deliveries from the same source.
        u,v = i+(direction==EAST), j+(direction==NORTH)
        if u+v > n:
            return
        dst = (k,u,v,"axis",direction,int(tag))
        wire(src,dst,1.)
        wire(src,dst,10.)

    def start(src, i, j, k):
        for a in (EAST, NORTH):
            axis(src,i,j,k,a,turns[i,j]==a)

    def interior(src,i,j,k,direction,symbol):
        # Select a row or column of a bank of ordinary middle ports.
        u,v = i+(direction==EAST), j+(direction==NORTH)
        if u+v > n:
            return
        delay = 1. if direction==EAST else 10.
        for pair in PAIRS:
            if pair[direction]==symbol:
                wire(src,(k,u,v,"meet",*pair),delay)

    start(ROOT,0,0,0)
    # Default: the emitting site has one fixed outgoing launch line labelled
    # by its COLUMN, irrespective of how many meetings there have been.
    # No two contacts can occur in that column on the same journey.
    # The optional sequential stack is used for the reunion comparator.
    for d in range(1, n+1):
        for i in range(d+1):
            j = d-i
            for k in range(i+1 if by_column else (d-1)//2+1):
                for a,tag in product((EAST,NORTH), (0,1)):
                    src = (k,i,j,"axis",a,tag)
                    records[src] = (i,j)
                    if tag:
                        markers.add(src)
                    axis(src,i,j,k,a,tag and turns[i,j]==a)
                    code = MARKER if tag and turns[i,j]!=a else QUIET
                    interior(src,i,j,k,1-a,code)
                for pair in PAIRS:
                    src = (k,i,j,"meet",*pair)
                    records[src] = (i,j)
                    tagged = MARKER in pair
                    active = (i,j) in marks or (spread and WAVE in pair)
                    if tagged:
                        markers.add(src)
                    can_meet = (k < i) if by_column else (d >= 2*k+2)
                    if tagged and active and can_meet:
                        # The firing itself, without an intervening decision,
                        # is wired to both axes of a new bank.
                        ticks.add(src)
                        start(src,i,j,i if by_column else k+1)
                    for a in (EAST,NORTH):
                        code = WAVE if active else (MARKER if tagged and turns[i,j]==a else QUIET)
                        interior(src,i,j,k,a,code)
    # Freeze all fan-outs. No callback to the compiler is needed at run time.
    all_nodes = set(records) | {ROOT}
    assert set(wiring) <= all_nodes
    assert all(v in all_nodes for edges in wiring.values() for v,_ in edges)
    return {s:tuple(wiring[s]) for s in all_nodes}, markers, ticks, records


def oracle(n, marks, turns, spread):
    """Check only. Examine rectangles after the actual circuit has run."""
    i=j=s=t=0
    events, route = [], []
    for depth in range(1,n+1):
        if turns[i,j] == EAST:
            i += 1
        else:
            j += 1
        route.append((i,j))
        if i==s or j==t:
            continue
        found = (any(s<u<=i and t<v<=j for u,v in marks)
                 if spread else (i,j) in marks)
        if found:
            events.append(depth)
            s,t = i,j
    return events, route


def trial(n, p, q, seed, spread=True, jitter=0., turn=None, by_column=True):
    marks, turns = field(n,p,q,seed,turn)
    wiring, markers, ticks, records = compile_wires(
        n,marks,turns,spread=spread,jitter=jitter,seed=seed+200,by_column=by_column)
    fired, touched = run(wiring)
    trace = sorted((t,records[src],src in ticks)
                   for src,t in fired.items() if src in markers)
    observed = [sum(pos) for t,pos,active in trace if active]
    targets, route = oracle(n,marks,turns,spread)
    assert observed == targets
    assert [pos for t,pos,active in trace] == route
    if not jitter:
        assert all(abs(t-LAUNCH-STEP*sum(records[src])) < 1e-8
                   for src,t in fired.items() if src != ROOT)
    return observed,(len(wiring),sum(map(len,wiring.values())),touched,len(fired))


def memory_test():
    # The final marker occupies the same physical address even though
    # the number of preceding contacts differs. Marks are identical.
    marks = {(1,1),(2,2),(3,3)}
    histories,exits = [],[]
    for word in ("ENENENEN","EENNENEN"):
        dirs = {(i,d-i):int(word[d]=="N") if d<8 else EAST
                for d in range(9) for i in range(d+1)}
        network, markers, ticks, coords = compile_wires(8,marks,dirs)
        actual,_ = run(network)
        histories.append(sorted(sum(coords[z]) for z in actual.keys() & ticks))
        last = [z for z in actual.keys() & markers if coords[z]==(4,4)]
        assert len(last)==1
        exits.append(last[0])
    assert histories == [[2,4,6],[3,6]] and exits[0]==exits[1]
    print("Different histories", histories, "same final marker address",exits[0])


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    print(f"Launch {LAUNCH:.9f}   nominal hop {STEP:.9f}")
    print("Physical cells include unreachable candidates in a rectangular allocation per site.")
    memory_test()
    base,stats = trial(36,.08,.72,177)
    print("Cells, wires, touched nonroot cells, FIREs incl. launch", *stats)
    print("Tick hops from one launch", *base)
    assert trial(36,.08,.72,177,by_column=False)[0] == base
    print("Same ticks with sequential banks instead of column banks")
    assert trial(36,.08,.72,177,jitter=.005)[0] == base
    print("Same tick hops after wire jitter up to 0.005")
    assert trial(20,0.,.5,31)[0] == []
    assert trial(20,1.,1.,31)[0] == []
    assert trial(20,1.,0.,31)[0] == []
    print("No marks or a single direction: no second launch")
    tested = count = 0
    for seed in range(12):
        for spread in (False,True):
            for q in (.50,.80,.90):
                events, stats = trial(18,.12,q,seed,spread,turn=9 if seed%2 else None)
                count += len(events)
                tested += 1
    print("Audited additional circuits, tagged hops, tick events",tested,tested*18,count)


if __name__=="__main__":
    main()
