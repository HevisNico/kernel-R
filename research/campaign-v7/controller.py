"""Campaign v7: the terminal-only self-trim controller. Pure Python: no simulator, no file, no clock.

THE CONTROLLER BOUNDARY. The controller talks to the network through one object, a `Terminal`, and through nothing
else. A Terminal offers exactly two calls, and every call is appended to its action log:
  reset()                         the reset / preset of the network (a new session from the preset);
  slot(k, open_ports, amps)       one slot: the dose levels at vlo + k (vhi - vlo) (k = 1: nominal), the idis gates of
                                  OPEN_PORTS open (every other gate closed), one probe pulse per port of AMPS at the
                                  amplitude given, then the output latch of every probed cell read (one bit per cell).
Logged as the declared actions, in this order per slot: `levels`, `gates`, `probe`, `latch`; a reset as `reset`.
A backend (sim_terminal.py, or a fake in the tests) may write internal node voltages to its own VERIFICATION records;
the controller never holds a reference to them, and boundary_check.py replays this module on the logged latch bits
alone and requires the same command stream, to the bit.

THE FROZEN ALGORITHM (research/self-trim-sim termprobe.py and termtrim.py at e7b3e182, with the v7 decisions D-3 and
D-4 (a)), identical for every cell. Per group (both: ports 1 and 2 read together; copy: port 1; either: port 1, then
port 2 in a second phase):
  CALIBRATION SESSION (from a preset):
    X0 = the crossing: bisection in log amplitude over [LO, HI], STEPS read-only probes (gates closed, levels nominal),
         every group of the phase in parallel; the crossing value is the bracket's geometric mid;
    climb: nominal writes (levels nominal, the group's gates open, the pulse at half the lower end of the last
         bracket: silent), each followed by a crossing, for the groups still above A_train, at most MAX_WRITES;
    the k = 1/4 point: one write at k = K_Q on every group of the phase, then a crossing X_q.
  THE PLAN (from the calibration's terminal measures only):
    n = the number of nominal writes; s* = (n - 1) + ln(X_{n-1} / A_train) / ln(X_{n-1} / X_n); phi = s* - (n - 1);
    D-3, A.4, A.5: target T = (1 - tau_min) / 2 steps (63/128 at tau_min = 1/64); u = (s* - T) mod 1, i.e.
         ds = phi - T if phi >= T, else phi + 1 - T; the write is SKIPPED when ds < tau_min;
    normalised dose(k) = A k + B, dose(1) = 1, from r = ln(X_n / X_q) / ln(X_{n-1} / X_n): B_est = (r - K_Q) / (1 - K_Q);
         the offset is CLAMPED, B = min(B_est, 0), A = 1 - B (dose(1) = 1 stays exact; B_est > 0 gives A = 1, B = 0,
         k = ds): under calibration noise B_est scatters both ways around a small negative value, and a positive one
         would command k < ds; then k = (ds - B) / A >= ds.
    tau_min used = max(tau_min given, K_MIN): no kept write lies below the write path's minimum; both are recorded.
    GUARD (A.6): a kept write with k < K_MIN is refused ("k below the write path's minimum"); with the clamp and
         tau_min >= K_MIN it cannot occur (an assertion that should never fire).
    D-4 (a): no maxWrites variant.
  THE TRIM SESSION (from a preset, the session that then runs): one write per kept group, at its k, the group's gates
    open, the pulse at half the lower end of X0's bracket; a both cell's two ports in ONE group write (the equal split).

A group is REFUSED (A.6; no write, recorded with its reason) when a crossing lies outside the probe range (the
bisection never fired, or always fired), when a write pulse fired, when it fires at the preset (n = 0), when the
trim would cross the threshold (s* < T, possible only at n = 1: the move u = s* + 1 - T, which only adds, exceeds s*),
when it is still above A_train after MAX_WRITES writes, or when its k lies outside the level box (0, 1]. Refusals and
skips are part of the plan, which is sealed. The A.6 conditions that need the sealed Lean record (a stop above
maxWrites, the equal split against a silent clause or the rail) are judged after stage D, by the analysis.

SINGLE-PORT SWITCH (A.3): with single_port=True the calibration session also measures, for every both cell, the
crossing of each port alone (after X0 and after X_q). The measures are recorded; they change no command of the plan.
"""
import hashlib
import json
import math

FORMAT_CALIB = "campaign-v7-calib/1"
FORMAT_PLAN = "campaign-v7-plan/1"
LO, HI, STEPS = 0.1, 8.0, 14          # A.2 (P-4): frozen constants of the controller, as termprobe.py
MAX_WRITES = 6                         # termtrim.py; a frozen constant (the "still above A_train" refusal)
K_Q = 0.25                             # A.3 (P-5): the k = 1/4 point, the second of the two frozen dose points
TAU_MIN = 1 / 64                       # D-3 / P-2: the skip threshold tau_min, in steps (a parameter of plan())
K_MIN = 1 / 64                         # the write path's minimum k (frozen, a property of the write path)
TARGET = (1 - TAU_MIN) / 2             # A.5: T = (step - tau_min) / 2 = 63/128 at the default (exact in binary)
DS_SKIP = TAU_MIN
K_BOX = (0.0, 1.0)                     # A.6: the level box, k in (0, 1]
DECLARED_ACTIONS = ("reset", "levels", "gates", "probe", "latch")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha_obj(obj):
    return hashlib.sha256(canon(obj).encode()).hexdigest()


def port_key(c, p):
    return f"{c}/{p}"


def parse_port(k):
    c, p = k.split("/")
    return c, int(p)


# ================================================================================================ the terminal

class Terminal:
    """The controller's only window on the network. Subclasses implement _reset() and _slot(k, open_ports, amps) ->
    {cell: bool}; this class keeps the action log. `verification` is the backend's, never the controller's."""

    def __init__(self):
        self.actions = []
        self.verification = []

    def _log(self, op, **kw):
        self.actions.append(dict(i=len(self.actions), op=op, **kw))

    def reset(self):
        self._log("reset")
        self._reset()

    def slot(self, k, open_ports, amps):
        k = 1.0 if k is None else float(k)
        open_ports = sorted({port_key(*p) if isinstance(p, tuple) else p for p in open_ports})
        amps = {(port_key(*p) if isinstance(p, tuple) else p): float(a) for p, a in amps.items()}
        self._log("levels", k=k)
        self._log("gates", open=open_ports)
        self._log("probe", amps=dict(sorted(amps.items())))
        fired = self._slot(k, [parse_port(x) for x in open_ports], {parse_port(x): a for x, a in amps.items()})
        cells = sorted({parse_port(x)[0] for x in amps})
        read = {c: bool(fired[c]) for c in cells}
        self._log("latch", read=read)
        return read

    def _reset(self):
        raise NotImplementedError

    def _slot(self, k, open_ports, amps):
        raise NotImplementedError


class ControllerView:
    """What the controller is handed: reset and slot, nothing else (no verification, no backend)."""
    __slots__ = ("reset", "slot")

    def __init__(self, terminal):
        self.reset, self.slot = terminal.reset, terminal.slot


# ================================================================================================ groups

def groups_of(cells):
    """CELLS: [(cell, gate)] in the network's order. Returns {phase: [(cell, group, ports)]}."""
    out = {0: [], 1: []}
    for c, gate in cells:
        if gate == "both":
            out[0].append((c, 0, (1, 2)))
        elif gate == "copy":
            out[0].append((c, 0, (1,)))
        elif gate == "either":
            out[0].append((c, 0, (1,)))
            out[1].append((c, 1, (2,)))
        else:
            raise ValueError(f"unknown gate {gate!r} of {c}")
    return {ph: g for ph, g in out.items() if g}


# ================================================================================================ the calibration session

def crossing(term, groups):
    """Parallel bisection in log amplitude over [LO, HI] for every group {cell: ports}: {cell: (lo, hi)}."""
    br = {c: [math.log(LO), math.log(HI)] for c in groups}
    for _ in range(STEPS):
        amps = {}
        for c, ports in groups.items():
            a = math.exp(sum(br[c]) / 2)
            for p in ports:
                amps[(c, p)] = a
        fired = term.slot(1.0, [], amps)
        for c in groups:
            mid = sum(br[c]) / 2
            br[c][1 if fired[c] else 0] = mid
    out = {}
    for c, b in br.items():
        x = dict(lo=math.exp(b[0]), hi=math.exp(b[1]))
        if b[1] == math.log(HI):
            x["edge"] = "never fired in the probe range"
        elif b[0] == math.log(LO):
            x["edge"] = "fired at every probe of the range"
        out[c] = x
    return out


def calibrate(term, cells, a_train, single_port=False):
    """The calibration session on TERM (reset first). CELLS: [(cell, gate)]; A_TRAIN: {gate: training amplitude}.
    Returns the calibration record: terminal measures only."""
    term.reset()
    res = {}
    for phase, G in sorted(groups_of(cells).items()):
        ports_of = {c: ports for c, g, ports in G}
        rec = {c: dict(cell=c, group=g, ports=list(ports), A_train=float(a_train[gate_of(cells, c)]), X=[],
                       writes=[]) for c, g, ports in G}

        def cross(active):
            x = crossing(term, {c: ports_of[c] for c in active})
            for c in active:
                rec[c]["X"].append(x[c])

        def write(active, k):
            amps = {(c, p): 0.5 * rec[c]["X"][-1]["lo"] for c in active for p in ports_of[c]}
            fired = term.slot(k, [(c, p) for c in active for p in ports_of[c]], amps)
            for c in active:
                rec[c]["writes"].append(dict(k=k, amp=amps[(c, ports_of[c][0])], fired=fired[c]))

        order = [c for c, g, ports in G]
        both = [c for c in order if len(ports_of[c]) == 2]

        def singles(when):
            if not (single_port and both):
                return
            for p in (1, 2):
                x = crossing(term, {c: (p,) for c in both})
                for c in both:
                    rec[c].setdefault("single_port", []).append(dict(when=when, port=p, X=x[c]))
        cross(order)
        singles("X0")
        for _ in range(MAX_WRITES):
            todo = [c for c in order if rec[c]["X"][-1]["hi"] > rec[c]["A_train"] and len(rec[c]["writes"]) < MAX_WRITES]
            if not todo:
                break
            write(todo, 1.0)
            cross(todo)
        write(order, K_Q)
        cross(order)
        singles("Xq")
        for c in order:
            res[f"{c}/g{rec[c]['group']}"] = dict(rec[c], phase=phase)
    return dict(format=FORMAT_CALIB, bisection=dict(lo=LO, hi=HI, steps=STEPS), max_writes=MAX_WRITES, k_q=K_Q,
                single_port=bool(single_port), groups=res)


def gate_of(cells, c):
    for x, g in cells:
        if x == c:
            return g
    raise KeyError(c)


# ================================================================================================ the plan

def trim_ds(phi, tau_min=TAU_MIN):
    """A.4: the move u in steps from phase PHI in [0, 1) to T = (1 - tau_min) / 2, and whether it is skipped."""
    target = (1 - tau_min) / 2
    ds = phi - target if phi >= target else phi + 1 - target
    return ds, ds < tau_min


def plan(calib, tau_min=TAU_MIN):
    """The trim commands from CALIB's terminal measures only. Returns the plan (to be sealed). TAU_MIN: the given
    skip threshold (the placeholder); the plan uses max(tau_min, K_MIN)."""
    if not 0 < tau_min < 1:
        raise ValueError(f"tau_min {tau_min!r}")
    given, tau_min = tau_min, max(tau_min, K_MIN)
    rows, writes = {}, []
    for key in sorted(calib["groups"], key=lambda k: (calib["groups"][k]["phase"], k)):
        r = calib["groups"][key]
        X = [math.sqrt(x["lo"] * x["hi"]) for x in r["X"]]
        nom = [w for w in r["writes"] if w["k"] == 1.0]
        n = len(nom)
        row = dict(n=n, crossings=X, A_train=r["A_train"], ports=r["ports"], cell=r["cell"])
        edge = next((f"X{j}: {x['edge']}" for j, x in enumerate(r["X"]) if x.get("edge")), None)
        if edge:
            row["refused"] = f"crossing outside the probe range ({edge})"
        elif any(w["fired"] for w in r["writes"]):
            row["refused"] = "a write pulse fired"
        elif n == 0:
            row["refused"] = "fires at the preset (n = 0)"
        elif X[n] > r["A_train"]:
            row["refused"] = f"still above the training amplitude after {n} writes"
        if "refused" in row:
            rows[key] = row
            continue
        step = math.log(X[n - 1] / X[n])
        s_star = (n - 1) + math.log(X[n - 1] / r["A_train"]) / step
        phi = s_star - (n - 1)
        if s_star < (1 - tau_min) / 2:
            row.update(s_star=s_star, phi=phi)
            row["refused"] = f"the trim would cross the threshold: s* {s_star:.6f} < T {(1 - tau_min) / 2:.6f}"
            rows[key] = row
            continue
        ds, skip = trim_ds(phi, tau_min)
        ratio = math.log(X[n] / X[n + 1]) / step
        B_est = (ratio - K_Q) / (1 - K_Q)
        B = min(B_est, 0.0)
        A = 1 - B
        k = (ds - B) / A
        amp = 0.5 * r["X"][0]["lo"]
        row.update(s_star=s_star, phi=phi, ds=ds, quarter_ratio=ratio, B_est=B_est, B=B, A=A, k=k, write_amp=amp)
        rows[key] = row
        if skip:
            row["skipped"] = f"ds {ds:.6f} below tau_min {tau_min:.6f} step"
            continue
        if not K_BOX[0] < k <= K_BOX[1]:
            row["refused"] = f"k {k:.6f} outside the level box (0, 1]"
            continue
        if k < K_MIN:
            row["refused"] = f"k {k:.6f} below the write path's minimum {K_MIN:.6f}"
            continue
        writes.append(dict(group=key, ports=[port_key(r["cell"], p) for p in r["ports"]], k=k, amp=amp, ds=ds,
                           split="equal" if len(r["ports"]) == 2 else None))
    out = dict(format=FORMAT_PLAN, decision="terminal only", tau_min=tau_min, tau_min_given=given, k_min=K_MIN,
               offset_rule="B = min(B_est, 0), A = 1 - B", target=(1 - tau_min) / 2,
               variant="D-4 (a): none", single_port=bool(calib.get("single_port", False)),
               groups=rows, writes=writes, calib_sha256=sha_obj(calib))
    out["sha256"] = sha_obj(out)
    return out


def check_plan(p):
    """A sealed plan's own hash: (ok, why)."""
    body = {k: v for k, v in p.items() if k != "sha256"}
    if p.get("format") != FORMAT_PLAN:
        return False, f"format {p.get('format')!r}"
    if sha_obj(body) != p.get("sha256"):
        return False, "plan sha256 does not match its content"
    return True, None


# ================================================================================================ the trim session

def commands(p):
    """The sealed command stream of the trim session: one slot per kept write, in plan order."""
    return [dict(k=w["k"], open=list(w["ports"]), amps={x: w["amp"] for x in w["ports"]}) for w in p["writes"]]


def trim(term, cmds, reset=True):
    """The trim session's writes on TERM: the sealed commands CMDS, replayed as they are (N0 and N1-N3 alike, D-2).
    The returned latch bits are recorded, never used."""
    if reset:
        term.reset()
    return [term.slot(c["k"], [parse_port(x) for x in c["open"]], {parse_port(x): a for x, a in c["amps"].items()})
            for c in cmds]


def both_trimmed(p):
    """D-9: the cells trimmed by an equal-split group write (a both cell with a kept write)."""
    return sorted({w["group"].split("/")[0] for w in p["writes"] if w.get("split") == "equal"})


def cost(actions, p=None):
    """A.9: per cell, the probe reads (gates closed), nominal writes (k = 1, a gate open), fractional writes (k < 1, a
    gate open) of an action log; with the plan P, its skipped writes."""
    out, slot = {}, {}
    for a in actions:
        if a["op"] in ("levels", "gates", "probe"):
            slot[a["op"]] = a
        elif a["op"] == "latch":
            k, opened = slot["levels"]["k"], {parse_port(x)[0] for x in slot["gates"]["open"]}
            for c in a["read"]:
                row = out.setdefault(c, dict(reads=0, nominal_writes=0, fractional_writes=0, skipped_writes=0))
                if c not in opened:
                    row["reads"] += 1
                elif k == 1.0:
                    row["nominal_writes"] += 1
                else:
                    row["fractional_writes"] += 1
            slot = {}
    for key, r in ((p or {}).get("groups") or {}).items():
        if "skipped" in r:
            out.setdefault(r["cell"], dict(reads=0, nominal_writes=0, fractional_writes=0, skipped_writes=0))["skipped_writes"] += 1
    total = {k: sum(r[k] for r in out.values()) for k in ("reads", "nominal_writes", "fractional_writes", "skipped_writes")}
    return dict(cells=out, total=dict(total, slots=sum(1 for a in actions if a["op"] == "latch")))
