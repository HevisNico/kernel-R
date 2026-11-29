"""Plan v5: the seed-move rule as a pure function. NOT USED IN v5, and not frozen.

v5 moves no seed; a lost machine's unstarted seeds are "not executed" and stay in the report with their cause. This
function is kept in development, with the independent cases H01-H09 that test it, for a later plan. No launcher or
analysis code imports it, and it is not in FREEZE_PINS.json.
"""
import statistics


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
