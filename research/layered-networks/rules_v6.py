"""Campaign v6: the rules of Appendix A that fix a count or a verdict, as pure functions (no I/O, no simulation).
campaign-v6/PREDICTION.md is the text; each function names its section. The analysis (analysis_v6.py) builds the
inputs from the published records and calls these functions; the launcher never calls them.

Per-instance inputs, as the analysis builds them:
- run summary R = dict(status, out_of_range, comparison):
  - status: "finished" (the record's status is "done"), "stopped_by_check" (analysis.own_check), or anything else
    (not completed: no record, a crash, a timeout, an interruption);
  - out_of_range: True when a recorded first-layer arrival left its sealed range (XOR3 only; None otherwise);
  - comparison: "held" or "refuted" from compare_d2.compare's "agrees" or "refuted" (None when not compared).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v5_rules  # noqa: E402

GROUPS = ("NOT1", "ANDOR3", "XOR3")
THRESHOLDS = dict(K0=dict(NOT1=30, ANDOR3=20, XOR3=20), K3=dict(NOT1=5, ANDOR3=5, XOR3=5))       # A.1
REHEARSAL2_FLOORS = dict(xor3_counted_K0=8, xor3_K3_candidates=3)                                # A.8
U_DEADLINE_S = 6 * 3600                                                                          # A.10

# the per-instance words
HELD, REFUTED = "held", "refuted"
PREMISE_VIOLATED = "premise violated, not counted"
NOT_COMPLETED = "not completed"
OBSERVED = "observed"               # the N0 of an ineligible instance (§3, A.5): no verdict
NO_PREDICTION = "no prediction"     # stage D not done
NO_ROOM = "no room"                 # K3: eligible without room_K3, observed only
FLAGGED_D4 = "premise flagged (D4)"


def compare_word(verdict):
    """compare_d2.compare's verdict -> held / refuted / None."""
    return {"agrees": HELD, "refuted": REFUTED}.get(verdict)


# ================================================================================================ A.3, the K0 level

def k0_instance(stage_d_done, eligible, n0):
    """A.3. ELIGIBLE: the frozen eligibility (XOR3: A.2; NOT1, ANDOR3: the kernel's K0). N0: the run summary.
    Dates first: an arrival out of range makes the instance premise violated, even when the run was stopped by its own
    check or its word differs. Otherwise a stop by its own check is a completed comparison and counts refuted."""
    if not stage_d_done:
        return NO_PREDICTION
    if not eligible:
        return OBSERVED
    n0 = n0 or {}
    if n0.get("out_of_range"):
        return PREMISE_VIOLATED
    if n0.get("status") == "stopped_by_check":
        return REFUTED
    if n0.get("status") == "finished" and n0.get("comparison") in (HELD, REFUTED):
        return n0["comparison"]
    return NOT_COMPLETED


# ================================================================================================ A.4, the K3 level

def k3_instance(stage_d_done, eligible, room_k3, rounds):
    """A.4, rule R1, through v5_rules.k3_instance. ROUNDS: {N1, N2, N3: run summary}. Returns (word, per round)."""
    if not stage_d_done:
        return NO_PREDICTION, {}
    if not eligible:
        return OBSERVED, {}
    if not room_k3:
        return NO_ROOM, {}
    word, per = v5_rules.k3_instance({k: v5_round(r) for k, r in (rounds or {}).items()})
    return {"held": HELD, "refuted": REFUTED, "premise_violated": PREMISE_VIOLATED,
            "not_completed": NOT_COMPLETED}[word], per


def v5_round(r):
    """A run summary in v5_rules.k3_round's terms (status finished / stopped_by_check, out_of_range, comparison)."""
    if r is None:
        return None
    return dict(status=r.get("status"), out_of_range=bool(r.get("out_of_range")), comparison=r.get("comparison"))


# ================================================================================================ A.5, the outcomes

def group_word(held, refuted, threshold):
    """A.5: refuted on one counted difference, which prevails over every count; established at the threshold of held
    instances; otherwise held on n / held on one instance / not established."""
    if refuted:
        return "refuted"
    if held >= threshold:
        return "established"
    if held >= 2:
        return f"held on {held} instances, not established"
    return "held on one instance" if held == 1 else "not established"


def group_verdict(words, threshold):
    """WORDS: the per-instance words of one group at one level, after A.9 and A.12. Counted = held + refuted."""
    held = sum(w == HELD for w in words)
    refuted = sum(w == REFUTED for w in words)
    return dict(held=held, refuted=refuted, counted=held + refuted, threshold=threshold,
                verdict=group_word(held, refuted, threshold))


def all_groups(verdicts):
    """A.5: refuted if any group is; established only if each group is; otherwise worded per group."""
    vs = [verdicts[g] for g in GROUPS if g in verdicts]
    if "refuted" in vs:
        return "refuted"
    if len(vs) == len(GROUPS) and all(v == "established" for v in vs):
        return "established"
    return "worded per group"


def u_verdict(record):
    """A.5: U is refuted if any R-cell read of a test slot in its record has an emission, whatever the record's
    status; it holds if the status is "done" and none has; otherwise (no record included) it is "not completed".
    RECORD: untrained_record.json."""
    if record is None:
        return NOT_COMPLETED, []
    fires = [dict(pattern=record["slots"][j]["info"].get("pattern"), cell=f"c{x['layer']}_{x['index']}")
             for j in record.get("tests", []) for x in record["slots"][j]["reads"] if x.get("emission") is not None]
    if fires:
        return REFUTED, fires
    return (HELD if record.get("status") == "done" else NOT_COMPLETED), []


def s_verdict(records):
    """A.5: S is judged on the skew slots recorded in the network run records, whatever each record's status: it holds
    if every both cell stays silent in every recorded skew slot, and is refuted otherwise. NOT_FINISHED lists, next to
    the verdict, the runs whose record's status is not "done", with that status. RECORDS: [(run name, the network run
    record, noisy_record.json)]; a record lists its skew slots in "skews"."""
    fired, slots, not_finished = [], 0, []
    for name, rec in records:
        if rec.get("status") != "done":
            not_finished.append(dict(run=name, status=rec.get("status")))
        for j in rec.get("skews", []):
            slots += 1
            r = rec["slots"][j]["reads"][0]
            if r.get("emission") is not None:
                fired.append(dict(run=name, slot=j, cell=(rec["slots"][j].get("info") or {}).get("cell")))
    return dict(verdict=REFUTED if fired else HELD, skew_slots=slots, fired=fired, not_finished=not_finished)


# ================================================================================================ A.9, D4

def d4_effect(d4_star, frozen, rows):
    """A.9. D4_STAR: the group's largest audited value (None without audit); FROZEN: 0.005. ROWS: [dict(id, word,
    keeps_margin)] for the counted instances of the group at one level (word held or refuted; keeps_margin from the
    regate at D4_STAR, None when not rechecked). Only an exceedance strictly above 0.005 triggers the check. An instance
    that loses its margin is flagged: a held one no longer counts; a refuted one stays counted and carries the mark.
    Returns {id: (word, flagged)}."""
    out = {}
    exceeds = d4_star is not None and d4_star > frozen
    for r in rows:
        lost = exceeds and r.get("keeps_margin") is False
        if lost and r["word"] == HELD:
            out[r["id"]] = (FLAGGED_D4, True)
        else:
            out[r["id"]] = (r["word"], bool(lost))
    return out


# ================================================================================================ A.10, U

def u_designation(seeds, fate):
    """A.10. SEEDS: the group's seeds in draw order. FATE: {seed: True (recorded eligible), False (recorded not
    eligible, stage D failed included), None or absent (its machine's record commit not public)}.
    Returns ("designated", seed), ("waiting", [seeds whose fate is unknown, up to the candidate]) or ("no eligible U",
    None) when every seed is known to be ineligible."""
    unknown = []
    for s in seeds:
        f = fate.get(s)
        if f is None:
            unknown.append(s)
            continue
        if f is True:
            return ("designated", s) if not unknown else ("waiting", unknown)
    return ("waiting", unknown) if unknown else ("no eligible U", None)


def u_status(designation, machine_holds, last_run_end_s, now_s, missing_records, deadline_s=U_DEADLINE_S):
    """A.10 on one machine that may run U (it holds a recorded-eligible seed of the group). The deadline is 6 hours
    after the end of its last N0-N3 run; each such machine has its own. Returns "run U", "wait", "not this machine",
    or ("U not designated", missing record commits). No fallback: past the deadline nothing else takes over."""
    state, x = designation
    if state == "designated":
        return "run U" if machine_holds(x) else "not this machine"
    if state == "no eligible U":
        return "not this machine"
    if last_run_end_s is not None and now_s - last_run_end_s >= deadline_s:
        return ("U not designated", sorted(missing_records))
    return "wait"


# ================================================================================================ A.8, A.11

def zero_noise_status(ran, identical, cause=None):
    """A.11: "verified" when the run happened and the identity holds; "failed" when it ran and differs (a new freeze);
    "not run" (with its cause) leaves the identity unverified."""
    if not ran:
        return dict(status="not run", cause=cause, verified=False)
    return dict(status="verified" if identical else "failed", cause=cause, verified=bool(identical))


def rehearsal2_outcome(any_refuted, xor3_counted_k0, xor3_k3_candidates, zero_noise):
    """A.8 and §8 step 4. ANY_REFUTED: a different letter, cell bit or output on a counted instance, K0 or K3, any
    group. Returns dict(outcome, reasons): "new freeze", "not conclusive" or "conclusive"."""
    reasons = []
    if any_refuted:
        reasons.append("a difference on a counted instance")
    if zero_noise.get("status") == "failed":
        reasons.append("the zero-noise identity failed")
    if reasons:
        return dict(outcome="new freeze", reasons=reasons)
    if xor3_counted_k0 < REHEARSAL2_FLOORS["xor3_counted_K0"]:
        reasons.append(f"{xor3_counted_k0} XOR3 counted at K0, fewer than 8")
    if xor3_k3_candidates < REHEARSAL2_FLOORS["xor3_K3_candidates"]:
        reasons.append(f"{xor3_k3_candidates} XOR3 K3 candidates, fewer than 3")
    if not zero_noise.get("verified"):
        reasons.append("the zero-noise identity is unverified")
    return dict(outcome="not conclusive" if reasons else "conclusive", reasons=reasons)


# ================================================================================================ A.12

def apply_checks(rows, machine_failed, global_failed):
    """A.12. ROWS: [dict(id, machine, level, word)]. A per-machine check failure: that machine contributes no held
    instance. A global failure: nothing is established. In both cases an observed difference on a counted instance
    stays refuted, whatever check failed. Returns (rows with the lowered words, global_failed)."""
    out = []
    for r in rows:
        w = r["word"]
        if w == HELD and machine_failed.get(r["machine"]):
            w = "not counted (a check of its machine failed)"
        out.append(dict(r, word=w))
    return out, bool(global_failed)


def final_group_verdict(v, global_failed):
    """A.12: after a global failure nothing is established; a refutation stays."""
    if global_failed and v["verdict"] != "refuted":
        return dict(v, verdict="not established", why="a global check failed (A.12)")
    return v
