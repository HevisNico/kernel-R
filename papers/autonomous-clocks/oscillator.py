"""One launch, then a fixed Kernel R feedback wire. Python 3.10+.

This is an analytical reduction for isolated pulse batches. No pulse count,
period, or future event list enters the oscillator. An observer limits the
number of firings it inspects. The nominal example uses one simultaneous
launch on three ports and routes each FIRE back to all three at F + D.
A second example uses one port with a prepared strong gain.

Scope: model/CELL.md and proof/lean/KernelR/Hybrid.lean in HevisNico/kernel-R.
This is a proposed router, not one of the repository's verified protocols.
The launch and fan-out, unit of time, energy pump and wire delay are supplied.
Each active auxiliary starts READY. There is no noise and no hidden current.
The reduction stops at a failed read. It never simulates that read's later
ERROR dose because there is then no source of another FIRE. Error-free
branches below are justified by bounds on the protected windows.
"""
from dataclasses import dataclass
from itertools import islice
from math import exp, expm1, log
from random import Random

A = log(4)
Q = log(2.5)  # SLOW log drop from 1/4 to 1/10
L = log(1.25) / .02
EPS = 1e-5


def h(t):
    return A / (A - .5) * (exp(-t / 2) - exp(-A * t))


def cross(fn, left, right):
    """First zero in a bracket where the function increases."""
    assert fn(left) <= 0 <= fn(right)
    for _ in range(60):
        mid = (left + right) / 2
        if fn(mid) < 0:
            left = mid
        else:
            right = mid
    return right


@dataclass(frozen=True)
class Port:
    gain: float
    input_ratio: float = 1.
    mark_ratio: float = 1.
    silent_ratio: float = 1.
    error_ratio: float = 1.
    birth_offset: float = 0.

    def window(self, launch):
        """MARK starts at a raw-sensor crossing, even if MAIN is closed."""
        offset = self.birth_offset if launch else 0.
        m = .975 * self.input_ratio / h(.02)
        start = cross(lambda t: offset * exp(-t / 2) + m * h(t) - .975,
                      0., .05)
        end = start + .02 / self.mark_ratio
        error = end + 1.06 / self.silent_ratio
        ready = error + .15 / self.error_ratio
        assert end < .05 and .99 < error < ready < 1.4 and ready > 1
        return start, end, self.mark_ratio * L


NOMINAL = tuple(map(Port, (.3, 1.2, .3)))


def dose(u, window):
    start, end, rate = window
    d = max(0., min(u, end) - start)
    return -.5 * expm1(-rate * d)


def integrated_dose(u, window):
    """Integral of the MARK-induced recovery increment, until reopening."""
    start, end, rate = window
    d = max(0., min(u, end) - start)
    return .5 * (d + expm1(-rate * d) / rate) + max(0., u - end) * dose(u, window)


def oscillator(delay, ports=NOMINAL, b=.08, q_offset=0., learn=True):
    """Yield (FIRE date, arrival-to-reopen lag, latency, recovery rate).
    Times relative to the single FIRE that issued the current batch suffice.
    """
    assert delay > 1.5 and 0 < b <= 1.1 and ports
    gain = sum(port.gain for port in ports)
    assert 1.79 < gain < 2.01
    arrival = 0.
    launch = True
    while True:
        windows = [p.window(launch) for p in ports]
        z = 0.
        if not launch and b * (delay - 1) < Q:
            def slow(u):
                extra = sum(integrated_dose(u, w) for w in windows) if learn else 0.
                return b * (delay - 1 + u) + extra - Q
            assert not learn or b + len(ports) * .1 < 1.1
            if slow(1.) <= 0:
                return
            z = cross(slow, 0., 1.)
            if learn:
                b += sum(dose(z, w) for w in windows)

        # The tail of a pulse is neither restarted nor renormalised.
        def excess(t):
            return q_offset * exp(-t / 2) + gain * exp(-A * z) * h(t - z) - .9
        limit = min(1., *(e + 1.06 / p.silent_ratio
                          for p, (_, e, _) in zip(ports, windows)))
        if z >= limit or excess(limit) <= 0:
            # For these silent controls, ERROR cannot rescue a crossing
            # while the original current remains. Exclude ambiguous regimes.
            assert limit == 1 and excess(1.) < 0
            return
        tau = cross(excess, z, limit)
        assert .5 < tau < limit  # MARK is over, ERROR lies wholly within FAST
        fire = arrival + tau
        yield fire, z, tau, b
        arrival = fire + delay
        q_offset = 0.
        launch = False


def full_mark_boundary(gain, b, count):
    """Critical delay when all MARK windows complete before reopening.
    Nominal rates. Equality at pulse expiry is deliberately left open.
    """
    z = cross(lambda t: .9 - gain * exp(-A * t) * h(1 - t), 0., 1.)
    assert z > .04
    mu = .02 + 1 / L - .02 / expm1(.02 * L)
    d = 1 + (Q + count * .1 * mu - (b + count * .1) * z) / b
    return d, z


def bounds():
    """Conservative numerical evaluations of analytic inequalities.

    These are floating-point checks of inequalities with slack, not a
    machine-checked proof. All fifteen PhysicalBox fabrication parameters
    may vary independently by up to ten percent. Thresholds are nominal.
    Gain caps never bind. Main and all sensors start READY.
    """
    assert log(A / .5) / (A - .5) > 1  # h increases through pulse expiry
    m = .975 / h(.02)
    assert EPS + 1.1 * m * h(.017) < .975 < .9 * m * h(.023) - EPS
    assert .023 + .02 / .9 < .046
    assert .017 + (.02 + 1.06) / 1.1 > .99
    assert .023 + (.02 + 1.06 + .15) / .9 < 1.4
    work = (3 * 4.4 + 3 * m * 1.1 + 1) * A + 1.1 + 4.5 * L * 1.1 + 2.4 * 1.1 * A / .15
    assert work < 265 < 500  # [50,100] remains invariant
    mu = 1 / L - .02 / expm1(.02 * L)
    assert .017 + mu / 1.1 > .025 and .023 + mu / .9 < .034
    # Solving SLOW under the full-dose hypothesis gives z after every
    # MARK ends, hence the hypothesis is self-consistent by monotonicity.
    lower = (Q - .08001 * (12.32 - 1) + .3 * .025) / .38001
    upper = (Q - .07999 * (12.29 - 1) + .3 * .034) / .37999
    assert .046 < lower < upper < .062
    assert EPS + 1.8 * exp(EPS) * h(.60) < .9
    assert 1.8 * exp(-EPS - A * .062) * h(.95 - .062) - EPS > .9
    assert 1 + Q / .37999 < 12.29
    # With MARK forcibly disabled, even the most favourable delay fails.
    # This control uses nominal rates so ERROR starts after pulse expiry.
    lag = 1 + Q / .08001 - 12.32
    assert lag > .13 and 1.8 * exp(EPS - A * lag) * h(1 - lag) < .9
    print(f"First return lag bounds  {lower:.9f} and {upper:.9f} (rounded)")
    print(f"Work upper estimate      {work:.6f}")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    bounds()
    d, z = full_mark_boundary(1.8, .08, 3)
    print(f"Nominal critical delay   {d:.9f}   limiting lag {z:.9f}")
    assert len(list(islice(oscillator(d - 1e-6), 2))) == 1
    assert len(list(islice(oscillator(d + 1e-6), 100))) == 100
    print("Fixed delay 12.30, one launch on three ports")
    print("       FIRE       lag      latency      b")
    trace = list(islice(oscillator(12.30), 1000))
    assert len(trace) == 1000
    for f, u, t, b in trace[:5]:
        print(f"{f:12.8f}  {u:.8f}  {t:.8f}  {b:.5f}")
    assert trace[0][3] == .08 and abs(trace[1][3] - .38) < 1e-12
    assert all(t[1:] == trace[2][1:] for t in trace[2:])
    period = 12.30 + trace[2][2]
    assert all(abs(y[0] - x[0] - period) < 1e-10
               for x, y in zip(trace[1:], trace[2:]))
    print(f"Stable period            {period:.9f}")
    assert len(list(islice(oscillator(12.30, learn=False), 2))) == 1
    assert len(list(islice(oscillator(12.20), 2))) == 1
    assert len(list(islice(oscillator(12.20, b=.38), 100))) == 100
    print("Cold at 12.20 or MARK disabled at 12.30: only the launch fires.")
    print("Already prepared at b=.38: 100 firings observed at 12.20.")
    # A true single-port seed also works if a strong gain is prepared.
    one = list(islice(oscillator(5.94, (Port(2.),), b=.18), 100))
    assert len(one) == 100 and abs(one[1][3] - .28) < 1e-12
    assert len(list(islice(oscillator(5.94, (Port(2.),), b=.18, learn=False), 2))) == 1
    print(f"Prepared single port     period {5.94 + one[-1][2]:.9f}")

    rng = Random(177)
    def eps():
        return rng.uniform(-EPS, EPS)
    for _ in range(512):
        ports = tuple(Port(p.gain * exp(eps()), *(rng.uniform(.9, 1.1) for _ in range(4)), eps())
                      for p in NOMINAL)
        b0, d0 = .08 + eps(), rng.uniform(12.29, 12.32)
        row = list(islice(oscillator(d0, ports, b0, eps()), 10))
        assert len(row) == 10 and .046 < row[1][1] < .062
        assert abs(row[1][3] - b0 - .3) < 1e-12
        assert all(t[1:] == row[2][1:] for t in row[2:])
    print("512 seeded parameter draws passed. Gain caps inactive throughout.")


if __name__ == "__main__":
    main()
