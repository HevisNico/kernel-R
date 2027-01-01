"""An exchange with no clocks in the messages. Python 3.10+ standard library.

The graph contains only destinations and port numbers. Input to run() is
one launch at cell 0. Branch labels and slot numbers are for audit only.
Each read uses the closed form of the nominal dynamics for the exercised
pulse regimes. Assertions reject unsupported cases. This is a finite
feed-forward circuit, with fresh copies for successive traversals.
"""
from heapq import heappop, heappush
from itertools import product
from math import exp, expm1, log

A, Q = log(4), log(2.5)
M, E = log(1.25)/.02, log(4)/.15
MU = .02+1/M-.02/expm1(.02*M)
ALL, MID, LEFT, RIGHT = (0, 1, 2), (1,), (0,), (2,)


def h(t):
    return A/(A-.5)*(exp(-t/2)-exp(-A*t))


class Cell:
    def __init__(self):
        self.last = self.open = self.last_fire = None
        self.excess = 0.
        self.g = [.3, 1.2, .3]
        self.b = .08
        self.events = []

    def receive(self, t, ports):
        assert len(ports) == len(set(ports))
        if self.last is not None and t-self.last <= 1.25:
            # At k=5 two distinct weak ports overlap. Their combined
            # response is bounded at all times by .6*h(1). The first
            # ERROR dose is on another port. Back-extrapolating the first
            # tail below is used only for the value at the second expiry.
            assert len(self.events) == 1 and self.last_fire is None
            assert ports == RIGHT and self.g[0] > .3 and self.g[2] == .3
            assert .6*h(1.) < .9 and 0 < t-self.last < 1
        x = self.excess if self.last is None else self.excess*exp(-(t-self.last-1)/2)
        self.last = t
        g = sum(self.g[i] for i in ports)
        z = 0.
        if self.open is not None and t < self.open:
            # One complete protected MARK in SLOW. No other regime is
            # used here. Check the predicted reopening against that assumption.
            assert len(ports) == 1 and t > self.last_fire+1 and x == 0
            assert self.b+.1 < 1.1
            z = (self.b*(self.open-t)+.1*MU)/(self.b+.1)
            assert z > 1  # the return expires before admission
            self.b += .1
            self.open = t+z

        fire = None
        if z:
            self.excess = 0.
        else:
            def value(u):
                return x*exp(-u/2)+g*h(u)
            end = value(1.)
            # With one simultaneous batch, the derivative multiplied by
            # exp(u/2) decreases up to expiry. A positive final slope proves
            # silence if the final value is low. A crossing must precede
            # expiry when that value is high.
            assert abs(end-.9) > 1e-8
            if end > .9:
                assert value(.04) < .9 and g*A*exp(-.04*A) > .45
                a, b = .04, 1.
                for _ in range(52):
                    mid = (a+b)/2
                    if value(mid) < .9:
                        a = mid
                    else:
                        b = mid
                fire = t+b
                self.last_fire = fire
                self.open = fire+1+Q/self.b
                assert self.open > t+1.25
                self.excess = 0.
            else:
                assert g*A/4 > end/2 or x+g*h(1.) < .9
                self.excess = end
        if fire is None and z < 1.25:
            dose = .8*(exp(-E*max(0., z-1.10))-.25)
            for i in ports:
                self.g[i] = min(4., self.g[i]*exp(dose))
        self.events.append((t, fire, z, tuple(self.g), self.b))
        return fire


def run(wires):
    """No route description, clock, range, sample count or reply date."""
    cells = [Cell() for edges in wires]
    queue = [(0., 0, ALL)]
    while queue:
        t, dst, ports = heappop(queue)
        fire = cells[dst].receive(t, ports)
        if fire is not None:
            for target, mask in wires[dst]:
                heappush(queue, (fire, target, mask))
    return cells


class Circuit:
    def __init__(self):
        self.edges = [[]]  # 0 receives the single launch

    def wire(self, src, dst=None, ports=ALL):
        if dst is None:
            dst = len(self.edges)
            self.edges.append([])
        self.edges[src].append((dst, ports))
        return dst

    def line(self, src, count):
        nodes = [src]
        for _ in range(count):
            nodes.append(self.wire(nodes[-1]))
        return nodes

    def link(self, src, k):
        # The final cell has two weak contacts and a two-port main input.
        line = self.line(src, 6)
        end = self.wire(src, ports=LEFT)
        if k is not None:
            assert 3 <= k <= 6
            # Same-source contacts are a simultaneous batch.
            if k == 6:
                self.edges[src][-1] = (end, (0, 2))
            else:
                self.wire(line[6-k], end, RIGHT)
        self.wire(line[6], end, (0, 1))
        return end

    def bank(self, arm, reply, history=False, read=True):
        """Four matched writers. Every flag is itself a nominal cell."""
        probes = self.line(reply, 9) if read else None
        cells = []
        for j in (None, 0, 2, 5):
            w = self.wire(arm)
            f = self.wire(w, ports=MID)
            if history:
                self.wire(0, w, RIGHT)
            self.wire(reply, w, MID)
            if read:
                if j is None:
                    self.wire(probes[9], w)
                elif j == 0:
                    self.wire(probes[9], w, (0, 1))
                else:
                    self.wire(probes[9-j], w, LEFT)
                    self.wire(probes[9], w, MID)
            cells.append((w, f, self.wire(f, ports=MID)))
        return cells

    def freeze(self):
        return tuple(tuple(edges) for edges in self.edges)


def decode(states, bank, reply):
    digits = []
    gains = []
    delays = []
    for w, flag, mark in bank:
        row = states[w].events
        armed = [f for t, f, *_ in row if f is not None and f < reply]
        assert len(armed) == 1
        rec, = [e for e in row if e[0] == reply]
        assert rec[1] is None and rec[2] > 1 and abs(rec[4]-.18) < 1e-10
        gains.append(rec[3][1])
        delays.append(reply-armed[0])
        bit = sum(e[1] is not None for e in states[flag].events)
        assert bit in (0, 1) and states[mark].last_fire is None
        assert abs(states[mark].g[1]-1.2*exp(.6*bit)) < 1e-10
        digits.append(str(bit))
    assert max(gains)-min(gains) < 1e-10
    assert max(delays)-min(delays) < 1e-10
    return delays[0], gains[0], "".join(digits)


def exchange(a, b, repeat=None, history=False, read=True):
    c = Circuit()
    arm = c.line(0, 6)[6]  # identical prelude in both history experiments
    send = c.wire(arm)
    arrival = c.link(send, a)
    turn = c.wire(arrival)
    back = c.link(turn, b)
    forward = c.wire(back)
    final = c.link(forward, a if repeat is None else repeat)
    left = c.bank(arm, back, history=history, read=read)
    right = c.bank(arrival, final, read=read)
    states = run(c.freeze())
    def date(i):
        return states[i].last_fire
    d = date(back)-date(send)
    e = date(final)-date(turn)
    l = decode(states, left, date(back))
    r = decode(states, right, date(final))
    if not history:
        assert abs(l[0]-d) < 1e-10
    assert abs(r[0]-e) < 1e-10
    return d, e, l, r


def loop(route, reference=(3, 5)):
    c = Circuit()
    arm = 0
    for k in reference:
        arm = c.link(arm, k)
    signal = 0
    for k in route:
        signal = c.link(signal, k)
    reply = c.line(signal, 2)[2]
    bank = c.bank(arm, reply)
    states = run(c.freeze())
    return decode(states, bank, states[reply].last_fire)


def recover(g):
    dose = log(g/1.2)
    assert 0 < dose < .6
    z = 1.10-log(.25+dose/.8)/E
    return 1+(Q+.1*MU-.18*z)/.08


def square(rotating):
    weights = {}
    for i in range(4):
        j = (i+1) % 4
        weights[i,j], weights[j,i] = (3, 5) if rotating or i%2 == 0 else (5, 3)
        weights[i,(i+2)%4] = 4
    pairs = []
    pair_gains = {}
    for i in range(4):
        for j in range(i+1, 4):
            d, e, l, r = exchange(weights[i,j], weights[j,i])
            assert abs(d-e) < 1e-10 and l[2] == r[2] == "1100"
            pairs.append(d)
            pair_gains[i,j] = l[1]
    cycles = [[weights[i%4,(i+s)%4] for i in range(0, 4*s, s)] for s in (1, -1)]
    # Exact data recovery is a post-run check using only recorded gains.
    # Place the clock zeros so that all edges from A are symmetric.
    tau = run(((),))[0].last_fire
    measured = {}
    triangles = []
    for i in range(4):
        for j in range(i+1, 4):
            mean = (recover(pair_gains[i,j])-tau)/2
            skew = 0.
            if i:
                fwd = loop((weights[0,i], weights[i,j], weights[j,0]), (4,))
                rev = loop((weights[0,j], weights[j,i], weights[i,0]), (4,))
                skew = (recover(fwd[1])-recover(rev[1]))/2
                triangles.append((fwd[2], rev[2]))
            measured[i,j], measured[j,i] = mean+skew, mean-skew
    # Compare against a separately propagated link in each direction.
    actual = {}
    for edge, k in weights.items():
        c = Circuit()
        terminal = c.link(0, k)
        states = run(c.freeze())
        actual[edge] = states[terminal].last_fire-states[0].last_fire
    offset = {0:0.}
    for i in range(1, 4):
        offset[i] = (actual[i,0]-actual[0,i])/2
    assert max(abs(measured[i,j]-(p+offset[j]-offset[i]))
               for (i, j), p in actual.items()) < 1e-10
    return pairs, [loop(path) for path in cycles], triangles


def compare(a, b):
    """Two signals, no range bins. a,b are lengths of the test paths only."""
    c = Circuit()
    x = c.line(0, 4*a)[-1]
    y = c.line(0, 4*b)[-1]
    flags = []
    for first, second in ((x, y), (y, x)):
        late = c.line(second, 2)[-1]
        w = c.wire(first, ports=(0, 1))
        c.wire(late, w, MID)
        flags.append(c.wire(w, ports=MID))
        # A separate cell starts probing only after both events arrived.
        clock = c.wire(first, ports=MID)
        c.wire(late, clock, MID)
        probes = c.line(clock, 30)
        for k in (22, 26, 30):
            c.wire(probes[k], w, LEFT)
    cells = run(c.freeze())
    return tuple(cells[f].last_fire is not None for f in flags)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    for a, b in product(range(1, 13), repeat=2):
        assert compare(a, b) == (a <= b, b <= a)
    print("144 ordered comparisons from physical flags passed.")
    print("Equal legs: k, round trip including turnaround, stored gain, local flags")
    for a, b in product(range(3, 7), repeat=2):
        d, e, left, right = exchange(a, b)
        assert abs(d-e) < 1e-10 and abs(left[1]-right[1]) < 1e-10
        assert left[2] == right[2]
        assert abs(recover(left[1])-d) < 1e-10
        unread = exchange(a, b, read=False)
        assert abs(left[1]-unread[2][1]) < 1e-10 and unread[2][2] == "0000"
        if a == b:
            assert left[2] == "1"*(a-2)+"0"*(6-a)
            print(a, f"{d:.9f}  {left[1]:.9f}", left[2], right[2])
    print("All 16 directed pairs and their unprobed controls passed.")
    for label, args in (("Matched", {}), ("Earlier weak input at A", {"history":True}),
                        ("Changed third traversal", {"repeat":6})):
        d, e, l, r = exchange(3, 3, **args)
        print(f"{label:25s} returns {d:.9f} {e:.9f}   flags", l[2], r[2])
        if "history" in args:
            assert abs(d-e) < 1e-10 and l[2] != r[2]
        if "repeat" in args:
            assert abs(d-e) > .07 and l[2] != r[2]
    base, first, tri1 = square(False)
    same, other, tri2 = square(True)
    assert max(abs(u-v) for u, v in zip(base, same)) < 1e-10
    assert tri1 == [("1100", "1100")]*3
    assert tri2 == [("1000", "1110")]*3
    print("ABC ABD ACD, flags for both orientations:")
    print("Balanced", tri1)
    print("Circulating", tri2)
    print("Six pair sums and three triangle differences recovered all 12 link times")
    print("up to station offsets in each nominal network.")
    print("Identical six round trips", " ".join(f"{d:.9f}" for d in base))
    for title, paths in (("Balanced", first), ("Circulating", other)):
        print(title, "loop readings after local reference",
              "   ".join(f"{d:.9f} {word}" for d, g, word in paths))
    assert [row[2] for row in first+other] == ["1100", "1100", "1000", "1111"]


if __name__ == "__main__":
    main()
