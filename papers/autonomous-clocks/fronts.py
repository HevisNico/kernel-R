"""One fixed layer of twelve R cells per nonroot site. Python 3.10+.

The run uses the first-FIRE reduction from wires.py. A new boundary
physically replaces the old outgoing wave at a tick. No cell is recycled.
Rectangles and route histories are used only for the independent audit.
"""
from itertools import product
from pathlib import Path
from random import Random
from runpy import run_path

lib = run_path(str(Path(__file__).with_name("wires.py")))
ROOT, LAUNCH, STEP, run, field, oracle = (
    lib[k] for k in ("ROOT", "LAUNCH", "STEP", "run", "field", "oracle"))

EAST, NORTH = range(2)
QUIET, WAVE, MARKER, RAY, TAGGED_RAY = range(5)
PAIRS = tuple(p for p in product(range(3), repeat=2) if p != (MARKER, MARKER))
# A ray gate is specified by its direction and its tag bit.
GATES = ([("ray", d, tag) for d, tag in product(range(2), repeat=2)]
         + [("meet", a, b) for a, b in PAIRS])


def launch(turn):
    return (TAGGED_RAY, RAY) if turn == EAST else (RAY, TAGGED_RAY)


def outputs(gate, turn, marked, spread):
    """Local wiring table. The two flags label gates for observation only."""
    kind, a, b = gate
    if kind == "ray":
        out = [QUIET, QUIET]
        out[a] = RAY
        if b:
            out[turn] = TAGGED_RAY if turn == a else MARKER
        return tuple(out), bool(b), False
    tagged = MARKER in (a, b)
    if marked or (spread and WAVE in (a, b)):
        if tagged:
            return launch(turn), True, True
        return (WAVE, WAVE), False, False
    out = [QUIET, QUIET]
    if tagged:
        out[turn] = MARKER
    return tuple(out), tagged, False


def compile_fronts(n, marks, turns, spread=True, jitter=0., seed=99):
    """Compile every candidate locally. No bank index or route traversal."""
    rng = Random(seed)
    wires, markers, ticks = {}, set(), set()

    def connect(src, i, j, signals):
        edges = []
        wires[src] = edges
        if i+j == n:
            return

        def link(dst, delay):
            perturb = rng.uniform(-jitter, jitter) if jitter else 0.
            edges.append((dst, delay+perturb))

        for d, signal in enumerate(signals):
            u, v = i+(d == EAST), j+(d == NORTH)
            if signal >= RAY:
                # Only this gate receives a duplicate. An ordinary message
                # from the other neighbour can excite only half a meet.
                dst = (u, v, "ray", d, signal-RAY)
                link(dst, 1.)
                link(dst, 10.)
            else:
                for pair in PAIRS:
                    if pair[d] == signal:
                        link((u, v, "meet", *pair), 1. if d == EAST else 10.)

    connect(ROOT, 0, 0, launch(turns[0, 0]))
    for level in range(1, n+1):
        for i in range(level+1):
            j = level-i
            for gate in GATES:
                src = (i, j, *gate)
                signals, tag, tick = outputs(gate, turns[i, j], (i, j) in marks, spread)
                connect(src, i, j, signals)
                if tag:
                    markers.add(src)
                if tick:
                    ticks.add(src)
    assert all(dst in wires for edges in wires.values() for dst, _ in edges)
    return {s: tuple(edges) for s, edges in wires.items()}, markers, ticks


def check(n, marks, turns, spread=True, jitter=0., seed=99):
    wires, markers, ticks = compile_fronts(n, marks, turns, spread, jitter, seed)
    fired, touched = run(wires)
    # One and only one firing at each site, including the root.
    assert len(fired) == (n+1)*(n+2)//2
    assert len(wires) == 1+12*(len(fired)-1)
    assert len({s[:2] for s in fired if s != ROOT}) == len(fired)-1
    if not jitter:
        assert all(abs(t-LAUNCH-STEP*(s[0]+s[1])) < 1e-8
                   for s, t in fired.items() if s != ROOT)
    trace = sorted(fired.keys() & markers, key=fired.get)
    observed = [s[0]+s[1] for s in trace if s in ticks]
    expected, route = oracle(n, marks, turns, spread)
    assert [s[:2] for s in trace] == route and observed == expected
    stats = (len(wires), sum(map(len, wires.values())), touched, len(fired))
    return observed, trace[-1], stats


def word_turns(word):
    n = len(word)
    return {(i, d-i): word[d] if d < n else EAST
            for d in range(n+1) for i in range(d+1)}


def symbolic(n, marks, turns, spread, seen):
    """Resolve each receiving site by its actual pair of incoming symbols."""
    out = {(0, 0): launch(turns[0, 0])}
    contacts, path = [], []
    for d in range(1, n+1):
        for i in range(d+1):
            j = d-i
            a = out[i-1, j][EAST] if i else None
            b = out[i, j-1][NORTH] if j else None
            if i and j:
                seen.add((a, b))
            rays = [(k, v) for k, v in enumerate((a, b)) if v in (RAY, TAGGED_RAY)]
            if rays:
                assert len(rays) == 1
                k, v = rays[0]
                assert (a, b)[1-k] in (None, QUIET, WAVE)
                gate = ("ray", k, v-RAY)
            else:
                assert (a, b) in PAIRS
                gate = ("meet", a, b)
            out[i, j], tag, tick = outputs(gate, turns[i, j], (i, j) in marks, spread)
            if tag:
                path.append((i, j))
            if tick:
                contacts.append(d)
    assert (contacts, path) == oracle(n, marks, turns, spread)


def exhaustive():
    n = 5
    # Outer-axis marks are never read. Only tagged gates use the turn.
    sites = [(i, d-i) for d in range(2, n+1) for i in range(1, d)]
    seen, count = set(), 0
    for word in product((EAST, NORTH), repeat=n):
        turns = word_turns(word)
        for bits in product(range(2), repeat=len(sites)):
            marks = {s for s, bit in zip(sites, bits) if bit}
            for spread in (False, True):
                symbolic(n, marks, turns, spread, seen)
                count += 1
    assert count == 65536 and len(seen) == 16
    print("Depth 5 symbolic cases, distinct interior input pairs", count, len(seen))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    marks, turns = field(36, .08, .72, 177)
    base, _, stats = check(36, marks, turns)
    print("Cells, wires, touched nonroot cells, FIREs incl. launch", *stats)
    print("Tick hops from one launch", *base)
    assert check(36, marks, turns, jitter=.005, seed=377)[0] == base
    print("Same ticks after wire jitter up to 0.005")
    for p, q in ((0., .5), (1., 1.), (1., 0.)):
        assert check(20, *field(20, p, q, 31))[0] == []
    print("No marks or a single direction: no second launch")
    exits, histories = [], []
    for word in ("ENENENEN", "EENNENEN"):
        turns = word_turns([int(c == "N") for c in word])
        hits, address, _ = check(8, {(1, 1), (2, 2), (3, 3)}, turns)
        exits.append(address)
        histories.append(hits)
    assert histories == [[2, 4, 6], [3, 6]] and exits[0] == exits[1]
    print("Different histories", histories, "same final marker address", exits[0])
    tested = count = 0
    for seed, spread, q in product(range(12), (False, True), (.5, .8, .9)):
        marks, turns = field(18, .12, q, seed, turn=9 if seed % 2 else None)
        events, _, _ = check(18, marks, turns, spread)
        count += len(events)
        tested += 1
    print("Additional pulse circuits, tagged hops, tick events", tested, 18*tested, count)
    exhaustive()
    # With all marks on, counts 1 through m share a tagged exit ray.
    tested = 0
    for m in range(1, 11):
        n = 2*m+1
        marks = {(i, d-i) for d in range(2, n+1) for i in range(1, d)}
        for k in range(1, m+1):
            word = "EN"*(k-1) + "E"*(m-k+1) + "N"*(m-k+2)
            turns = word_turns([int(c == "N") for c in word])
            hits, address, _ = check(n, marks, turns)
            assert len(hits) == k and address == (m, m+1, "ray", NORTH, 1)
            tested += 1
    print("All-marked routes with a common exit for each m through 10", tested)


if __name__ == "__main__":
    main()
