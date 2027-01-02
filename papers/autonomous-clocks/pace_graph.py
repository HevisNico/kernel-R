"""Event replay of both immediate-wire experiments. Python 3.10+.

This builds the graph and propagates from a root, separately from pace.py.
The only queue entries are deliveries due at the triggering FIRE. Sinks
are passive. We replay the reader and witness with divider.py on their
actual input trains. No observation boundary affects a cell decision.
"""
from heapq import heappush, heappop
from itertools import product
from math import exp
from pathlib import Path
from runpy import run_path

here = Path(__file__).parent
base = run_path(str(here/"ranging.py"))
receiver = run_path(str(here/"divider.py"))["receiver"]
Cell, Circuit = base["Cell"], base["Circuit"]
ALL, MID, LEFT = base["ALL"], base["MID"], base["LEFT"]


def propagate(circuit, root, until, collectors=()):
    edges = circuit.freeze()
    cells = [Cell() for _ in edges]
    arrivals = {s:[] for s in collectors}
    queue = [(0., root, ALL)]
    while queue:
        t, i, ports = heappop(queue)
        if t >= until:
            break
        if i in arrivals:
            assert ports == MID
            arrivals[i].append(t)
            continue
        fire = cells[i].receive(t, ports)
        if fire is not None:
            for j, mask in edges[i]:
                heappush(queue, (fire, j, mask))
    return cells, arrivals


def node(c):
    c.edges.append([])
    return len(c.edges)-1


def pair(c, a, b):
    out = c.wire(a, ports=MID)
    return c.wire(b, out, MID)


def station(c):
    ring = c.line(node(c), 20)
    c.wire(ring[-1], ring[0])
    path = c.line(ring[0], 18)
    rails = {}
    for key in product((0, 1), repeat=2):
        rail = c.line(node(c), 18)
        rails[key] = rail[0]
        c.wire(rail[18], ring[0])
        for yes, target in zip(key, (ring[0], path[18])):
            if yes:
                for i in (0, 6):
                    c.wire(rail[i], target, (0, 2))
                c.wire(rail[12], target, MID)
    remote = c.line(path[9], 18)
    readers = (pair(c, ring[0], path[18]), pair(c, ring[0], ring[18]),
               pair(c, ring[15], path[18]), pair(c, path[9], remote[18]))
    return rails, readers


def record(dates):
    rows = list(receiver(iter(dates)))
    events = [r.arrival+r.latency for r in rows if r.latency is not None]
    followers = list(receiver(iter(events)))
    pairs = ["".join(str(int(r.latency is not None)) for r in rows[i:i+2])
             for i in range(0, len(rows)-1, 2)]
    assert len(pairs) > 40 and len(set(pairs[12:])) == 1
    assert followers and (followers[-1].rate < .19 or followers[-1].rate > .67)
    return pairs[-1], int(followers[-1].rate < .19)


def two_stations():
    c = Circuit()
    stations = [station(c), station(c)]
    launches = {}
    for a, b in product(stations[0][0], stations[1][0]):
        root = node(c)
        c.wire(root, stations[0][0][a])
        # Unequal lead-ins. B has no simultaneous-start requirement.
        c.wire(c.line(root, 5)[-1], stations[1][0][b])
        launches[a,b] = root
    collectors = [r for _, readers in stations for r in readers]
    for keys, root in launches.items():
        _, dates = propagate(c, root, 650, collectors)
        for key, (_, readers) in zip(keys, stations):
            joint, clock, path, remote = [record(dates[r]) for r in readers]
            assert remote == clock
            assert key == (clock[1], path[1])
            assert joint[0] == ("01" if key == (1, 0) else "11")
            assert clock[0] == ("01" if key[0] else "11")
            assert path[0] == ("10" if key[1] else "11")
    print("16 launches on the same pair of stations passed.")
    print("At least 41 full pairs per reader. Local and remote clock codes agree.")
    print("Clock and path witness states distinguish all four histories at each end.")


def special(c, src, n):
    line = c.line(src, n)
    term = c.wire(line[-1])
    c.wire(line[-4], term, MID)
    return term


def finite_read():
    c = Circuit()
    starts = {}
    link = node(c)
    start_copy = node(c)
    for quick, drift in product((0, 1), repeat=2):
        one = c.line(node(c), 4)
        two = c.line(one[4], 4)
        starts[quick,drift] = one[0]
        duplicate = c.wire(two[3])
        if quick:
            c.wire(two[0], two[4], LEFT)
            c.wire(two[0], duplicate, LEFT)
        else:
            c.wire(one[0], one[4], LEFT)
        c.wire(c.line(two[4], 20)[-1], two[4])
        c.wire(two[4], link)
        c.wire(duplicate, start_copy)
        if drift:
            c.wire(special(c, duplicate, 16), link, LEFT)
    m = c.wire(link, ports=MID)
    n = c.wire(m, ports=MID)
    writer = c.wire(special(c, start_copy, 27))
    c.wire(n, writer, MID)
    c.wire(c.line(n, 3)[-1], writer, MID)
    memory = c.wire(writer, ports=MID)
    c.wire(c.line(start_copy, 50)[-1], memory, LEFT)
    logs = {}
    for key, root in starts.items():
        # Well after the last side dose, before the next remote arrival.
        cells, _ = propagate(c, root, 44)
        arrivals = [e[0] for e in cells[m].events]
        assert len(arrivals) == 3
        assert abs(arrivals[0]-cells[start_copy].last_fire) < 1e-10
        result = cells[memory].g[0]
        assert abs(result-.3*exp(.6*key[0])) < 1e-10
        logs[key] = arrivals
        print("Clock %d link %d" % key, "first three arrivals",
              *(f"{x:.9f}" for x in arrivals), "side", f"{result:.9f}")
    r, s = logs[1,0], logs[0,1]
    assert all(abs(a-b) < 1e-10 for a,b in zip(r[:2], s[:2]))
    assert .15879 < s[2]-r[2] < .15880
    print("First two arrivals coincide. The third resolves this pair.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    two_stations()
    finite_read()
