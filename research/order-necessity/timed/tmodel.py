"""Timed abstraction of guarded cells (scratch, development).
Cells in a DAG; each port has an integer gain in [0,C] (start 0); cell threshold theta>0.
A read = timed external arrivals {line: time}. Each cell is processed in topological order; a fire at F
reaches each downstream port at F + delay(edge). Within a read gains are frozen; writes apply at read end.
Cell dynamics within a read (protection lasts the rest of the read => at most one fire per read):
  - an arrival when READY and no window open opens a window [t0, t0+w]; arrivals in the window charge the cell;
  - the cell fires at the first arrival time at which the sum of gains of charged ports (each port once) >= theta;
  - after a fire every later arrival is masked (no charge, no write) and joins the firing episode;
  - a window that ends silent writes +1 to each charged port (cap C) and closes its episode.
Episode set = ports charged or masked in one episode. Timed competition at c: two distinct intersecting episode sets."""
import itertools

W = 1.0

def cell_read(ports_times, gains, theta, w=W):
    """ports_times: list of (time, port). Returns (fire_time or None, episodes[(set, fired)], writes set)."""
    arr = sorted(ports_times)
    episodes = []; writes = set(); fire = None
    cur = None  # dict(t0, charged:set, eset:set)
    i = 0
    while i < len(arr):
        t = arr[i][0]
        grp = {p for (tt, p) in arr if tt == t}
        while i < len(arr) and arr[i][0] == t: i += 1
        if fire is not None:
            cur["eset"] |= grp; continue
        if cur is not None and t > cur["t0"] + w + 1e-12:
            episodes.append((frozenset(cur["eset"]), False)); writes |= cur["charged"]; cur = None
        if cur is None:
            cur = dict(t0=t, charged=set(), eset=set())
        cur["charged"] |= grp; cur["eset"] |= grp
        if sum(gains[p] for p in cur["charged"]) >= theta:
            fire = t
    if cur is not None:
        if fire is not None: episodes.append((frozenset(cur["eset"]), True))
        else: episodes.append((frozenset(cur["eset"]), False)); writes |= cur["charged"]
    return fire, episodes, writes

def net_read(net, g, times, C=4, record=None):
    """net: list of cells (ports=[(kind,idx,delay)], theta). g: tuple of gains (flattened). times: {line: t}.
    Returns new g, fire pattern (tuple of fire times or None), wrote flag. record: dict cell->set of episode sets."""
    g = list(g); fires = []; off = 0; wrote = False
    for c, (ports, theta) in enumerate(net):
        pt = []
        for k, (kind, idx, d) in enumerate(ports):
            if kind == "x" and idx in times: pt.append((times[idx] + d, k))
            if kind == "c" and fires[idx] is not None: pt.append((fires[idx] + d, k))
        gains = {k: g[off + k] for k in range(len(ports))}
        f, eps, wr = cell_read(pt, gains, theta)
        fires.append(f)
        if record is not None:
            for S, _ in eps: record.setdefault(c, set()).add(S)
        for k in wr:
            if g[off + k] < C: g[off + k] += 1; wrote = True
        off += len(ports)
    return tuple(g), tuple(fires), wrote

def competes(record):
    for c, sets in record.items():
        for S, T in itertools.combinations(sets, 2):
            if S & T: return True
    return False

def untimed_competes(record):
    """untimed-style check: union of episode sets in a read = read pulsed set (diagnostic only)"""
    return competes(record)
