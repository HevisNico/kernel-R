"""Immediate pulse experiments for speed.tex, Python 3.10+.

Wiring is selected before launch. The ready chain is replayed with
invariant_graph.py. For the primed chain we replay the timing circuit
and solve each overlapping charge response between the third input and
expiry. Floating-point checks here complement the inequalities in speed.py.
"""
from decimal import Decimal as D, localcontext
from math import exp, inf, log
from pathlib import Path
from runpy import run_path

here = Path(__file__).parent
sim = run_path(str(here/"invariant_graph.py"))
design = run_path(str(here/"speed.py"))
Circuit, Cell, ALL, run, node = (sim[k] for k in ("Circuit","Cell","ALL","run","node"))
h = sim["h"]
H = h(1.)
T = Cell().read(0.,ALL)
R = 1+log(2.5)/1.1


def block(c, src, m, slow):
    stages = c.line(src,m+1)
    end = c.wire(stages[-1])
    c.wire(stages[0 if slow else 1], end, (0,))
    return end


def trial(m, slow):
    c = Circuit()
    i = block(c,0,m,slow)
    return run(c.freeze(),0,inf)[i].fire-T


def trained(n):
    # A finite bank of one-shot timing lines. Adjacent taps on a line
    # differ by T. The lines themselves differ by one block substitution.
    step = trial(3,True)-trial(3,False)
    count = int(T/step)
    assert 0 < T-count*step < step < .022
    c = Circuit()
    stride = n+36
    lines = []
    for k in range(count+1):
        p = 0
        for j in range(count):
            p = block(c,p,3,j < k)
        lines.append(c.line(p,81*stride+n+4))
    chain = c.line(node(c),n-1)
    # Choose the closest available tap offline for each private echo.
    # Absolute time zero for this calculation is the first main arrival.
    warm = [Cell() for _ in chain]
    echo_gaps = []
    schedule = [1]*11+[0]*23+[1]*23+[2]*23
    for row, port in enumerate(schedule):
        arrival = T*stride*row
        c.wire(lines[0][row*stride],chain[0])
        for i,cell in enumerate(warm):
            fire = cell.read(arrival,ALL)
            assert fire is not None
            wanted = arrival+1.335
            picks = []
            for k in range(count+1):
                j = round((wanted-k*step)/T)
                picks.append((abs(j*T+k*step-wanted),k,j))
            err,k,j = min(picks)
            assert err < .011 and 0 <= j < len(lines[k])
            t = j*T+k*step
            echo_gaps.append(t-arrival)
            c.wire(lines[k][j],chain[i],(port,))
            assert cell.read(t,(port,)) is None
            arrival = fire
    clear, test = lines[0][80*stride], lines[0][81*stride]
    c.wire(clear,chain[0])
    c.wire(test,chain[0])
    graph = c.freeze()
    # Throw away all states used to select the taps. One event at root 0.
    state = run(graph,0,inf)
    previous = state[test].fire
    delays = []
    for p in chain:
        cell = state[p]
        assert len(cell.dates) == 82 and cell.g == [4.,4.,4.] and cell.b == 1.1
        delays.append(cell.fire-previous)
        previous = cell.fire
    assert min(echo_gaps) > 1.32 and max(echo_gaps) < 1.35
    assert all(abs(d-.057087736815)<1e-10 for d in delays)
    print(f"Recovered chain: {len(graph)} cells, {n} test relays, 80 preparation rounds.")
    print("Selected echo gaps %.9f to %.9f" % (min(echo_gaps),max(echo_gaps)))
    print("All 3 gains at 4 and b at 1.1. Test latencies %.12f to %.12f"
          % (min(delays), max(delays)))
    print("Test transit time %.12f" % (previous-state[test].fire))


def prepare(n, budget):
    pattern = design["cascade"](n,D(budget))
    c = Circuit()
    lanes = [0]*3
    for m,(b,d) in enumerate(zip(*pattern),2):
        for i,k in enumerate([0,b,d]):
            for j in range(max(b,d)):
                lanes[i] = block(c,lanes[i],m,j < k)
    state = run(c.freeze(),0,inf)
    a,b,u = (state[i].fire for i in lanes)
    return b-a,u-b


def contrast(n,budget):
    # The same rail events reach every relay on R, then L+M. No signal
    # reaches an active slot. The third contact is added only in ON.
    gap,test = prepare(n,budget)
    assert 1.93 < gap < 1.95 and .98 < test < 1
    x = .3*H*exp(-(gap-1)/2)
    g = .3*exp(.6)
    def base(t):
        return x*exp(-t/2)+1.5*h(t)
    miss = .9-base(1.)
    assert miss > 1e-11
    # OFF peaks below threshold everywhere. ON uses the preceding FIRE
    # as its only extra contact. Until age 1, all three gains are fixed.
    dates = [test]
    for j in range(n):
        start = dates[-1]
        def y(t):
            return base(t)+g*h(t-start)
        assert y(start) < .9 < y(1.)
        lo,hi = start,1.
        for _ in range(60):
            t = (lo+hi)/2
            if y(t)<.9:
                lo=t
            else:
                hi=t
        assert start < hi < 1 and hi+R > 2
        dates.append(hi)
    assert dates[-1]-test < float(budget)
    print(f"Floating replay: OFF 0, ON {n} firings. Total transit {dates[-1]-test:.9E}.")
    print("First and last relay intervals %.9E %.9E" % (dates[1]-test, dates[-1]-dates[-2]))
    print("Settled middle gains: OFF %.9f ON %.9f" % (1.2*exp(.6),1.2))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    trained(12)
    with localcontext() as ctx:
        ctx.prec = 125
        design["constants"]()
        contrast(8,".02")
        contrast(64,".01")
