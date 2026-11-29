"""Plan v5: the decision rules as pure functions (no I/O, no simulation). Development only.

Each function is the single statement of one rule of the plan, so that the launcher, the analysis and the independent
test cases (tests/v5_cases) read the same code:
- `start_decision`: which jobs a machine starts now (N0 first per machine, at most 2 XOR3 in flight, duplicates before
  noisy rounds, noisy rounds only once every own D and N0 is final with a documented status);
- `disk_decision`: the batch refusal and the per-step disk guard (soft margin defers noisy rounds first, hard floor
  holds everything, nothing deleted);
- `move_plan`: the seed-move rule (check times, triggers, target, which seeds may move);
- `introducing_commit`: the commit of a seal-log history that introduced a seal file, and the duplicate's equality;
- `compare_round`: one round of one instance against its seal (bound (b) on arrival dates first, then the words);
- `noise_table`: designation, comparisons, report counts and failed rows over N0..N3;
- `verdict_table`: the K0 verdict per group over counted instances.
Times in ns, separations in us, sizes in GB.
"""
import statistics

XOR3_IN_FLIGHT = 2
NOISY = ("N1", "N2", "N3")
CHAIN = ("deck", "inv", "D", "N0")
CONTROLS = ("U",)
FINAL = ("done", "failed", "timeout", "interrupted", "refused", "held_for_disk", "not_run")
THRESHOLDS = dict(NOT1=30, ANDOR3=20, XOR3=20)
DIRECT_NS = 11200


# ================================================================================================ launch (F)

def documented_final(job):
    """A final status is documented when it is done, or when it carries a non-empty cause."""
    if job["status"] == "done":
        return True
    return job["status"] in FINAL and bool((job.get("cause") or "").strip())


def start_decision(machine, free_cores, jobs):
    """The ordered list of job ids MACHINE starts now, one core each.
    Order of service: duplicates first, then the chain steps (deck, inv, D, N0) in list order, then the controls (U),
    then the noisy rounds.
    - A chain step or a noisy round of an XOR3 instance starts only while fewer than 2 XOR3 instances are in flight on
      the machine. An instance is in flight while any of its chain steps or noisy rounds runs, and also between two
      chain steps (a chain step done, a later one pending), so that a started chain keeps its place.
    - The noisy rounds start only once every chain step of the machine's OWN instances (origin == machine, runs_on ==
      machine) is final with a documented status; a duplicate, running or pending, never blocks them; another
      machine's steps never do.
    - A job starts only if it is pending and runs on this machine. A job of another kind is never started here."""
    mine = [j for j in jobs if j.get("runs_on") == machine]
    own_chain = [j for j in mine if j["kind"] in CHAIN and j.get("origin") == machine]
    chain_final = all(documented_final(j) for j in own_chain)
    inst = lambda j: j["id"].split("/")[0]
    x3 = [j for j in mine if j["tag"] == "XOR3" and j["kind"] in CHAIN + NOISY]
    in_flight = {inst(j) for j in x3 if j["status"] == "running"}
    for i in {inst(j) for j in x3}:
        ch = [j for j in x3 if inst(j) == i and j["kind"] in CHAIN]
        if any(j["status"] == "done" for j in ch) and any(j["status"] == "pending" for j in ch):
            in_flight.add(i)
    pending = [j for j in mine if j["status"] == "pending"]
    order = ([j for j in pending if j["kind"] == "dup"] + [j for j in pending if j["kind"] in CHAIN]
             + [j for j in pending if j["kind"] in CONTROLS] + [j for j in pending if j["kind"] in NOISY])
    start, cores = [], free_cores
    for j in order:
        if cores <= 0:
            break
        if j["kind"] in NOISY and not chain_final:
            continue
        if j["kind"] in CHAIN + NOISY and j["tag"] == "XOR3" and inst(j) not in in_flight:
            if len(in_flight) >= XOR3_IN_FLIGHT:
                continue
            in_flight.add(inst(j))
        start.append(j["id"])
        cores -= 1
    return start


# ================================================================================================ disk (G)

def disk_decision(allowance_gb, estimated_peak_gb, free_gb, largest_noisy_raw_gb, candidates, guard_gb=20.0):
    """The batch is refused when estimated_peak + guard > allowance (the proven writable space). Then, per step:
    - free < guard (the floor): nothing starts; every N0 candidate, own or duplicate (and any other chain step), is
      held_for_disk with its cause; every noisy round is deferred_for_disk with its cause;
    - guard <= free < guard + largest noisy raw (the soft margin): noisy rounds are deferred_for_disk with their cause,
      N0 and duplicates start;
    - otherwise everything starts.
    'Below' is strict. `deferred` lists the ids of `deferred_for_disk`. Nothing is ever deleted here."""
    out = dict(batch_refused=estimated_peak_gb + guard_gb > allowance_gb, start=[], deferred=[], deferred_for_disk=[],
               held_for_disk=[], deleted=[])
    if out["batch_refused"]:
        return out
    soft = guard_gb + largest_noisy_raw_gb
    for c in candidates:
        noisy = c["kind"] in NOISY
        if free_gb < guard_gb and not noisy:
            out["held_for_disk"].append(dict(id=c["id"], cause=f"held for disk: {free_gb} GB free, below the floor "
                                                                 f"{guard_gb} GB"))
        elif free_gb < soft and noisy:
            where = (f"below the floor {guard_gb} GB" if free_gb < guard_gb else
                     f"below the soft margin {soft} GB (guard {guard_gb} + largest noisy raw {largest_noisy_raw_gb})")
            out["deferred_for_disk"].append(dict(id=c["id"], cause=f"deferred for disk: {free_gb} GB free, {where}"))
            out["deferred"].append(c["id"])
        else:
            out["start"].append(c["id"])
    return out


# ================================================================================================ seed moves (H)

def move_plan(now_min, check_interval_min, machine_order, machines, seeds):
    """The seed-move rule.
    - Checks happen only at multiples of check_interval_min after the batch start (now > 0).
    - A machine's trigger fires when its session is lost, or when its progress is below half the median progress of
      the other machines.
    - A seed of a triggered machine moves only if no part of its chain has started (deck, inverters, D, N), it has no
      status entry, and it has never been moved before.
    - It moves to the first machine in the fixed order that has finished its batch (and is not the triggered one); if
      none has finished, it does not move.
    - Every move is published before the seed's first run on its new machine."""
    is_check = now_min > 0 and now_min % check_interval_min == 0
    out = dict(is_check_time=is_check, triggered=[], moves=[], publish_before_first_run=[])
    if not is_check:
        return out
    for m in machine_order:
        st = machines[m]
        others = [machines[o]["progress"] for o in machine_order if o != m]
        if st["session_lost"] or (others and st["progress"] < statistics.median(others) / 2):
            out["triggered"].append(m)
    for s in sorted(seeds, key=lambda x: x["seed"]):
        if s["machine"] not in out["triggered"]:
            continue
        if any(s["chain_started"].values()) or s["status_entries"] or s["moved_before"]:
            continue
        to = next((m for m in machine_order if m != s["machine"] and machines[m]["batch_finished"]
                   and not machines[m]["session_lost"]), None)
        if to is None:
            continue
        out["moves"].append(dict(seed=s["seed"], to=to, **{"from": s["machine"]}))
        out["publish_before_first_run"].append(s["seed"])
    return out


# ================================================================================================ duplicates (I)

def introducing_commit(history, seal_path, seal_sha256):
    """The earliest commit of the (first-parent, oldest-first) history whose change sets seal_path to seal_sha256, or
    None. The branch tip read by the duplicate plays no part (the efa09019 rule)."""
    for h in history:
        if h["changes"].get(seal_path) == seal_sha256:
            return h["commit"]
    return None


def duplicate_check(seal_path, origin_log, history, fetch_tip, fetched_seal_sha256):
    intro = introducing_commit(history, seal_path, fetched_seal_sha256)
    mismatch = [k for k, a, b in (("seal_sha256", origin_log["seal_sha256"], fetched_seal_sha256),
                                  ("commit", origin_log["commit"], intro)) if a != b]
    return dict(equal=not mismatch, introduced_commit=intro, mismatch=mismatch, tip_read=fetch_tip)


# ================================================================================================ one round (D, E)

def first_violation(ranges, arrivals):
    """Bound (b) on a round summary: arrivals.c1_0 / c1_1 = [{read, direct, inverter}] relative to T. The FIRST arrival
    outside its sealed range, scanning c1_0 then c1_1, reads in order, the direct port before the inverter port."""
    for cell in ("c1_0", "c1_1"):
        for a in arrivals.get(cell) or []:
            for port, sealed in (("direct", [DIRECT_NS]), ("inverter", ranges.get(cell) or [])):
                v = a.get(port)
                if v is not None and v not in sealed:
                    return dict(cell=cell, read=a["read"], port=port, observed_rel_ns=v)
    return None


def compare_round(sealed_words, sealed_ranges, observed):
    """held | refuted | premise_violated_not_counted | not_compared, and the first violation. Arrival dates are judged
    first; an instance with no sealed ranges (NOT1, ANDOR3) is compared on its words only."""
    if observed is None or observed.get("status") != "finished":
        return "not_compared", None
    v = first_violation(sealed_ranges, observed.get("arrivals") or {}) if sealed_ranges else None
    if v is not None:
        return "premise_violated_not_counted", v
    words = observed.get("words") or {}
    return ("refuted" if any(words.get(k) != w for k, w in sealed_words.items()) else "held"), None


def noise_table(instances, rounds):
    """Section E: the seal designates every frozen-eligible instance for N1-N3, whatever N0 gives."""
    elig = lambda i: bool(i.get("eligible") if i["tag"] == "XOR3" else i.get("eligible_K0"))
    designated = [i["id"] for i in instances if elig(i)]
    out = dict(designated={r: list(designated) for r in NOISY}, comparisons={}, official_verdict={}, report={},
               report_distinct_seeds={}, failed_rows=[])
    by = {i["id"]: i for i in instances}
    for r in ("N0",) + NOISY:
        rr = rounds.get(r) or {}
        out["comparisons"][r] = {}
        for iid in designated:
            out["comparisons"][r][iid] = compare_round(by[iid]["sealed_words"], by[iid]["sealed_ranges"], rr.get(iid))[0]
            o = rr.get(iid)
            if o is not None and o.get("status") in ("failed_to_start", "failed_to_finish"):
                out["failed_rows"].append(dict(round=r, id=iid, status=o["status"], cause=o.get("cause")))
        fin = [iid for iid in designated if (rr.get(iid) or {}).get("status") == "finished"]
        comp = [iid for iid in fin if out["comparisons"][r][iid] != "not_compared"]
        out["report"][r] = dict(designated=len(designated), finished=len(fin), compared=len(comp))
        seeds = lambda ids: len({by[i]["seed"] for i in ids})
        out["report_distinct_seeds"][r] = dict(designated=seeds(designated), finished=seeds(fin), compared=seeds(comp))
    out["official_verdict"] = {iid: c for iid, c in out["comparisons"]["N0"].items()}
    order = {r: k for k, r in enumerate(("N0",) + NOISY)}
    out["failed_rows"].sort(key=lambda x: (order[x["round"]], x["id"]))
    return out


# ================================================================================================ verdict (K)

def verdict_table(instances):
    """Section K: an instance is counted only if it was eligible before N, its N0 finished, and it was not
    premise-violated. Per tag: refuted if any counted instance is refuted; otherwise held when counted >= the
    threshold, else below_threshold."""
    per, excluded = {}, []
    for i in instances:
        t = per.setdefault(i["tag"], dict(counted=0, held=0, refuted=0))
        if not i["eligible_before_N"]:
            excluded.append(dict(id=i["id"], cause="not_eligible"))
        elif i["N0"] != "finished":
            excluded.append(dict(id=i["id"], cause="N0_not_finished"))
        elif i.get("premise_violated"):
            excluded.append(dict(id=i["id"], cause="premise_violated"))
        else:
            t["counted"] += 1
            t["refuted" if i["comparison"] == "refuted" else "held"] += 1
    for tag, t in per.items():
        t["verdict"] = ("refuted" if t["refuted"] else "held" if t["counted"] >= THRESHOLDS[tag] else "below_threshold")
    return dict(per_tag=per, excluded=excluded)
