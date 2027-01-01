"""Immediate wires, one launch, native R latencies. Python 3.10+.

This is a numerical interval check of the circuits in direct.tex, not a
general hybrid simulator. Ordinary ring relays use the proved rest-to-fire
reduction. The changing cell, receiver and follower integrate their own
state with trace.py. Distinct branches can be evaluated independently.
Unresolved temporal comparisons cause assertion failures.
"""
from decimal import Decimal as D, localcontext
from itertools import islice
from pathlib import Path
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("trace.py")))
Box, Cell, h, crossing = (lib[k] for k in ("Box", "Cell", "h", "crossing"))


def solve(g):
    return crossing(lambda x: g*h(x), D(".04"), D(1))


def fmt(v):
    assert v.hi-v.lo < D("1e-11")
    return f"{(v.hi+v.lo)/2:.9f}"  # display only


def tail(z):
    assert 0 < z < 1
    return 4*(-A*z).exp()*h(1-z)


def wire_ring(n, stride=3, echo=False):
    """Fixed contacts only. A triplet is one delivery to each of three ports."""
    assert n >= 20 and stride >= 3 and n % stride == 0
    graph = {}
    for i in range(n):
        edges = [((i+1) % n, "triplet")]
        if i % stride == 0:
            edges.append(("receiver", "single"))
        if echo and i == 3:
            edges.append((1, "single"))
        graph[i] = tuple(edges)
    return graph


def pulses(graph, port=None, cut=False, audit=None):
    """Yield the raw receiver arrivals. No delay or period argument.

    No ring cell except 1 ever sees anything but one recovered triplet.
    Only cell 1 can also receive a single-port echo. The optional cut
    removes the shortcut after both adjustment variables have saturated.
    It is an intervention, not part of the unperturbed autonomous run.
    """
    gate = Cell()
    if port is not None:
        gate.g = Box(port)
        other = D("1.8")-D(port)
    last = {}
    attached = port is not None
    t, src = tau, 0  # one seed triplet at rest at time 0
    last[src] = t
    while True:
        successor = None
        for dst, kind in graph[src]:
            if dst == "receiver":
                yield t
            elif kind == "single":
                assert dst == 1 and port is not None
                if attached:
                    assert gate.read(t) is None
                    if audit is not None:
                        audit.append((gate.lag, gate.g, gate.b))
                    if cut and gate.b == D("1.1") and gate.g.lo == gate.g.hi == 4:
                        attached = False
            else:
                assert successor is None and kind == "triplet"
                if dst == 1 and port is not None:
                    # Only the echo port changes gain. All sensors see the
                    # primary triplet, with MARK open and ERROR protected.
                    assert gate.open is None or t > gate.open
                    learned = gate.g
                    gate.g = learned+other
                    u = gate.read(t)
                    assert u is not None and ".12" < u < ".668"
                    gate.g = learned
                else:
                    if dst in last:
                        assert t-last[dst] > R0
                    u = tau
                successor = (t+u, dst)
        t, src = successor
        last[src] = t


def observe(arrivals, length, follower=False):
    """The bound stops observation only. Neither cell sees the slot index."""
    a, b = Cell(), Cell()
    records = []
    for t in islice(arrivals, length):
        u = a.read(t)
        v = b.read(t+u) if follower and u is not None else None
        records.append((t, u, v, a.lag, a.g, a.b, b.g, b.b))
    return records


def word(records):
    return "".join("0" if r[1] is None else "1" for r in records)


def ring_checks():
    assert 19*tau > R0 and 18*tau < R0
    assert D("1.5")*h(Box(1)) < ".9"
    z = (Q-D(".08")*(18*tau-1))/D(".38")
    assert D("1.8")*(-A*z).exp()*h(1-z) < ".9"
    work = (3*4+3*D(".975")/h(Box(".02"))+1)*A+D("1.1")
    work += D("4.5")*Box("1.25").ln()/D(".02")+D("2.4")*A/D(".15")
    assert work < 241
    print("Triplet latency", fmt(tau), "  receiver gap", fmt(T))
    print("Simple cold rings: minimum 20. Nominal work bound below 241.")
    for n in (21, 24, 30, 33):
        data = list(islice(pulses(wire_ring(n)), 100))
        assert all(abs((b-a-T).lo) < D("1e-32") and abs((b-a-T).hi) < D("1e-32")
                   for a, b in zip(data, data[1:]))
    print("Identical receiver drive on 21, 24, 30, 33 cells (100 arrivals each).")


def nominal():
    r = observe(pulses(wire_ring(21)), 48, True)
    assert [i for i in range(20) if r[i][1] is None] == [0,2,3,5,7,9,11,14,18]
    assert r[11][4].lo == r[11][4].hi == 4 and r[18][5] == D("1.1")
    assert r[19][1] < T-R and r[20][3].hi == 0
    assert word(r[20:]) == "111111101"*3+"1"
    print("Cold receiver, slots 0 to 19", word(r[:20]))
    print("From slot 20", word(r[20:29]), "  successive latencies")
    print("  ".join(fmt(v) if v is not None else "silent"
                    for _, v, *_ in r[20:29]))
    dates = [t+u for t, u, *_ in r[20:30] if u is not None]
    gaps = [b-a for a, b in zip(dates, dates[1:])]
    assert all(x > C for x in gaps)
    assert r[30][6].lo == r[30][6].hi == 4 and r[30][7] == D("1.1")
    assert all(v is None if u is None else v is not None and
               v.lo == lam.lo and v.hi == lam.hi for _, u, v, *_ in r[34:])
    print("Inter-fire gaps in one block", " ".join(map(fmt, gaps)))
    print("Mean output gap / input gap = 9/8. Mean output gap", fmt(9*T/8))
    print("Follower copies from slot 34. Latency", fmt(lam), "  minimum spacing", fmt(C))

def block(d):
    """Saturated receiver starting with a full pulse from rest."""
    u = lam
    lags = []
    while True:
        z = R+u-d
        lags.append(z)
        if tail(z) < ".9":
            return lags
        assert tail(z) > ".9"
        u = crossing(lambda x: 4*(-A*z).exp()*h(x-z), z.hi, D(1))


def length_checks():
    # The return is monotone in the current lag and antitone in the gap.
    high = block(Box("1.999"))
    low = block(Box("2.003"))
    assert len(high) == len(low) == 7
    assert high[5] < ".48718" and low[6] > ".48719"
    assert tail(Box(".48718")) > ".9" > tail(Box(".48719"))
    print("Band [1.999,2.003]  maximum lag 6", fmt(high[5]),
          " minimum lag 7", fmt(low[6]))
    # Any skipped pulse in this regime leaves enough current for a short
    # latency on the next pulse. The pulse after that sees a full reset.
    assert Box("1.999")-R > ".166" and C < "2.028"
    residual = tail(Box(".834"))*Box("-.514").exp()
    assert residual*Box("-.083").exp()+4*h(Box(".166")) > ".9"
    assert D(".9")*Box("-.4995").exp() < ".55"
    assert D(".55")+4*h(Box(".04")) < ".9"
    assert 20*Box("1.999")/3 > R0  # triplet return in the 21-cell family
    # At the critical side gain we stop before the limiting equality.
    cold = observe((i*C for i in range(22)), 22)
    assert cold[18][5] == D("1.1") and cold[18][4].lo == cold[18][4].hi == 4
    assert cold[19][1] is None and cold[20][1] < C-R and cold[21][3].hi == 0
    side = (D(".9")/h(C/3)-D("1.2"))/2
    print("Critical side gain", fmt(side), "  strict prefix through slot 21", word(cold))
    for value in ("2.000", "2.010", "2.015", "2.020", "2.025", "2.027"):
        d = Box(value)
        m = len(block(d))
        print("Saturated branch, spacing", value, "responses", m+1, "per", m+2)


def echoes():
    # Even the earliest possible reopening cannot trigger an extra firing.
    assert 2*tau > "1.25" and tail(R-2*tau) < ".873"
    assert 20*tau+D(".12")-tau > R0 and 20*tau > R0
    for port in ("1.2", ".3"):
        print("Echo port initially", port)
        for cut in (False, True):
            log = []
            source = pulses(wire_ring(21, echo=True), port, cut, log)
            r = observe(source, 15*7)
            assert all(lag > "1.25" for lag, g, b in log[:5])
            assert all(lag < "1.10" for lag, g, b in log[5:])
            assert log[10][1].lo == log[10][1].hi == 4 and log[10][2] == D("1.1")
            assert len(log) == (11 if cut else 15)
            if not cut:
                print("  Echo lags 5 and 6", fmt(log[4][0]), fmt(log[5][0]))
            periods = [r[i+7][0]-r[i][0] for i in range(0, len(r)-7, 7)]
            assert all(p > "13.46" for p in periods)
            assert all("13.998" < p < "13.999" for p in periods[:6])
            assert periods[6] < "13.85"
            u = periods[-1]-20*tau
            g = Box(4)+D("1.8")-D(port)
            x = Box(0) if cut else tail(R-2*tau)*((1-18*tau)/2).exp()
            limit = crossing(lambda t: x*(-t/2).exp()+g*h(t), D(".12"), D(".668"))
            for p in periods[12:]:
                assert "-1e-12" < p-20*tau-limit < "1e-12"
            # The fourth tap (index 3) is a full reset in each settled lap.
            assert word(r[12*7:]) == "1011111"*3
            for i in (12, 13, 14):
                assert r[7*i+3][3].hi == 0
                assert r[7*i+3][1] is not None
                assert r[7*i+2][1] is not None and r[7*i+2][1] < T-R
            print("  Cut" if cut else "  Kept", "  period", fmt(periods[-1]),
                  "  ratio to plain ring", fmt(periods[-1]/(21*tau)),
                  "  final lap", word(r[-7:]))


def main():
    global A, Q, tau, T, R0, R, lam, C
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    with localcontext() as ctx:
        ctx.prec = 70
        lib["configure"]()
        A, Q = Box(4).ln(), Box("2.5").ln()
        tau, lam = solve(D("1.8")), solve(4)
        R0, R = 1+Q/D(".08"), 1+Q/D("1.1")
        T, C = 3*tau, R+lam
        ring_checks()
        nominal()
        length_checks()
        echoes()


if __name__ == "__main__":
    main()
