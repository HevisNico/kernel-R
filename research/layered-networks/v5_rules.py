"""Plan v5: the decision rules as pure functions (no I/O, no simulation). Pinned by the v5 freeze (FREEZE_PINS.json).

Each function is one statement of a rule of the plan, read by the independent cases (tests/v5_cases) through
tests/v5_cases_adapter.py. Which code the campaign itself runs:
- EXECUTED by the running code:
  - `start_decision` and `disk_decision`: launch_v5.Runner.schedule (through launch_v5.decide / disk_gate);
  - `verdict_table` (K0) and `verdict_table_k3` (K3, R1): analysis_v5.layer_v5 (verdict_v5), on every sealed instance;
    the analysis refuses if either disagrees with the counting of the rows;
  - `rehearsal2_k3` (R2): analysis_v5 in rehearsal mode, on the sealed XOR3 of rehearsal 2.
- A SPECIFICATION of a rule the running code implements elsewhere, checked equal to it on every case input by the
  adapter (a disagreement fails the case):
  - `compare_round` and `first_violation` (bound (b), then the words): the analysis runs arrival_bound.check_record
    through report_v5.round_report; the adapter runs both on the same arrivals;
  - `noise_table`: the analysis runs stage_d7.fields (the designation, sealed) and report_v5.noise_counts; the
    adapter compares the designation, the per-round premise and the report counts;
  - `introducing_commit` and `duplicate_check`: the duplicate runs campaign.probe on its home's seal branch; the
    adapter replays each case's history as a real git branch and compares the introducing commit.
- `duplicate_check` also states the duplicate's equality rule (seal sha256 and introducing commit).
- `must_be_pinned_refusal`: EXECUTED by launch_v5.prepare and analysis_v5.main in campaign mode, on the files of
  MUST_BE_PINNED_V5.
Times in ns, separations in us, sizes in GB. The seed-move rule is not used in v5 (dev/campaign_v5/move_plan_dev.py).
"""
LN = "research/layered-networks/"
MUST_BE_PINNED_V5 = tuple(LN + p for p in (
    "launch_v5.py", "analysis_v5.py", "report_v5.py", "stage_d7.py", "arrival_bound.py", "eligibility_v5.py",
    "v5_rules.py", "CHAIN_CHECK_REFERENCE.json", "dev/rehearsal1/replay/replay.py"))
XOR3_IN_FLIGHT = 2
NOISY = ("N1", "N2", "N3")
CHAIN = ("deck", "inv", "D", "N0")
CONTROLS = ("U",)
FINAL = ("done", "failed", "timeout", "interrupted", "refused", "held_for_disk", "not_run")
THRESHOLDS = dict(NOT1=30, ANDOR3=20, XOR3=20)
DIRECT_NS = 11200


# ================================================================================================ pins

def must_be_pinned_refusal(pinned, mismatched):
    """The reason campaign mode refuses, or None: a file of MUST_BE_PINNED_V5 missing from FREEZE_PINS.json (PINNED,
    the pinned paths), or pinned with another sha256 than the tree's (MISMATCHED, the paths that differ)."""
    missing = [p for p in MUST_BE_PINNED_V5 if p not in pinned]
    differ = [p for p in MUST_BE_PINNED_V5 if p in mismatched]
    why = ([f"v5 files not in FREEZE_PINS.json: {missing}"] if missing else []) + (
        [f"v5 files that differ from FREEZE_PINS.json: {differ}"] if differ else [])
    return "; ".join(why) or None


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
    """Section E: the seal designates every frozen-eligible instance for N1-N3, whatever N0 gives. official_verdict is
    the K0 verdict of each instance (its N0); the K3 level is verdict_table_k3."""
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

COMPLETED_N0 = ("finished", "stopped_by_check")


def verdict_table(instances):
    """Section K. An instance is counted only if it was eligible before N, its N0 COMPLETED (finished, or stopped by its
    own check because of what the circuit did, which is a completed comparison and counts refuted), and its N0
    arrivals were in their sealed ranges (not premise-violated). The dates are judged first: an eligible instance
    whose N0 arrivals left their sealed ranges is "premise_violated", whether or not its N0 completed. A crash, a timeout, a failure to start or an
    interruption is not completed: "N0_not_finished", with the run's cause as detail. A finished N0 with no comparison
    is not counted either (never held by default). Per tag: refuted if any counted instance is refuted; otherwise held
    when counted >= the threshold, else below_threshold. `published` lists every instance in publication order,
    the premise-violated ones first (whatever their word, stopped by their own check included), then the others in
    input order."""
    per, excluded, top, rest = {}, [], [], []
    for i in instances:
        t = per.setdefault(i["tag"], dict(counted=0, held=0, refuted=0))
        (top if i.get("premise_violated") else rest).append(i["id"])
        n0 = i["N0"]
        if not i["eligible_before_N"]:
            excluded.append(dict(id=i["id"], cause="not_eligible", detail=None))
        elif i.get("premise_violated"):
            excluded.append(dict(id=i["id"], cause="premise_violated", detail=i.get("N0_cause")))
        elif n0 not in COMPLETED_N0:
            excluded.append(dict(id=i["id"], cause="N0_not_finished", detail=i.get("N0_cause")))
        elif n0 == "stopped_by_check":
            t["counted"] += 1
            t["refuted"] += 1
        elif i.get("comparison") in ("held", "refuted"):
            t["counted"] += 1
            t[i["comparison"]] += 1
        else:
            excluded.append(dict(id=i["id"], cause="N0_not_finished",
                                 detail=i.get("N0_cause") or "N0 finished, but no comparison"))
    for tag, t in per.items():
        t["verdict"] = ("refuted" if t["refuted"] else "held" if t["counted"] >= THRESHOLDS[tag] else "below_threshold")
    return dict(per_tag=per, excluded=excluded, published=top + rest)

# ================================================================================================ the K3 level (R1, R2)

THRESHOLDS_K3 = dict(NOT1=5, ANDOR3=5, XOR3=5)       # thresholds.json's K3 values, read and checked by the analysis
REHEARSAL2_K3_MIN = 3                                  # R2: the K3 floor of rehearsal 2 for XOR3
REHEARSAL2_MAIN_XOR3 = 20


def k3_round(r):
    """R1.1, one noisy round on its own. R = dict(status, out_of_range, comparison): status "finished" (compared),
    "stopped_by_check" (stopped by its own check, a completed comparison) or anything else (not completed);
    out_of_range True when a recorded arrival of that round left its SEALED range (the same ranges as N0, the 50 ns
    guard as is); comparison "held" or "refuted" (the letters, cell bits and outputs). The dates are judged first: a
    round out of range has its letters NOT judged. Returns "out_of_range", "refuted", "held" or "not_completed"."""
    if r is None:
        return "not_completed"
    if r.get("out_of_range"):
        return "out_of_range"
    if r.get("status") == "stopped_by_check":
        return "refuted"
    if r.get("status") == "finished" and r.get("comparison") in ("held", "refuted"):
        return r["comparison"]
    return "not_completed"


def k3_instance(rounds):
    """R1.2-4 on the three rounds {N1, N2, N3: round}: refuted as soon as one round is refuted (a round with its dates
    in range and a differing letter, or stopped by its own check with no arrival out of range), even when another round
    is out of range: a premise violation in one round never erases a refutation observed in another; otherwise
    "premise_violated" (not counted, published first) when at least one round is out of range; otherwise "held" when
    the three rounds are complete and conforming; otherwise "not_completed" (a missing round)."""
    v = {k: k3_round(rounds.get(k)) for k in NOISY}
    if "refuted" in v.values():
        return "refuted", v
    if "out_of_range" in v.values():
        return "premise_violated", v
    return ("held" if all(x == "held" for x in v.values()) else "not_completed"), v


def verdict_table_k3(instances):
    """The K3 level, an official level counted apart from K0. An instance is a K3 candidate when its seal certifies the
    margin (room_K3, fixed by stage D before any network run) and, for XOR3, it has the frozen v5 eligibility
    (eligible_before_N); an instance without room is published as observed, with no claim ("no_room"). A candidate is
    then judged by k3_instance on its rounds: counted when held or refuted; "premise_violated" and "not_completed" are
    not counted. Per tag: refuted if any counted instance is refuted; otherwise held when the held count reaches
    THRESHOLDS_K3 (5), else below_threshold. `published`: the premise-violated instances first, then the others in input
    order."""
    per, excluded, top, rest, rows = {}, [], [], [], {}
    for i in instances:
        t = per.setdefault(i["tag"], dict(counted=0, held=0, refuted=0))
        if not (i.get("room_K3") and i.get("eligible_before_N")):
            excluded.append(dict(id=i["id"], cause="no_room" if not i.get("room_K3") else "not_eligible"))
            rest.append(i["id"])
            continue
        word, per_round = k3_instance(i.get("rounds") or {})
        rows[i["id"]] = dict(word=word, rounds=per_round)
        (top if word == "premise_violated" else rest).append(i["id"])
        if word in ("held", "refuted"):
            t["counted"] += 1
            t[word] += 1
        else:
            excluded.append(dict(id=i["id"], cause=word,
                                 detail=sorted(k for k, x in per_round.items() if x in ("out_of_range", "not_completed"))))
    for tag, t in per.items():
        t["verdict"] = ("refuted" if t["refuted"] else "held" if t["held"] >= THRESHOLDS_K3[tag] else "below_threshold")
    return dict(per_tag=per, excluded=excluded, published=top + rest, instances=rows)


def rehearsal2_k3(xor3_seals, wave_ran):
    """R2, read from the SEALS before any network run, without any letter. XOR3_SEALS: one dict per sealed XOR3 of
    rehearsal 2, {index (1..32), eligible (the frozen v5 eligibility), room_K3}. The complementary wave of 12 (indices
    21-32) runs when fewer than 3 of the first 20 are K3 candidates (eligible AND room_K3); this rule is added to the
    K0 rule of the wave, which it never removes. With the wave run (WAVE_RAN), the count is over all 32; if it stays
    under 3, the result is "not conclusive for XOR3 under noise"."""
    cand = lambda xs: sum(1 for x in xs if x.get("eligible") and x.get("room_K3"))
    first = cand([x for x in xor3_seals if x["index"] <= REHEARSAL2_MAIN_XOR3])
    total = cand(xor3_seals if wave_ran else [x for x in xor3_seals if x["index"] <= REHEARSAL2_MAIN_XOR3])
    return dict(first_20=first, wave_required_by_K3=first < REHEARSAL2_K3_MIN, total=total,
                conclusive_K3=total >= REHEARSAL2_K3_MIN,
                verdict=None if total >= REHEARSAL2_K3_MIN else "not conclusive for XOR3 under noise")
