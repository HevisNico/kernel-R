"""Blind verifier of the race-order test (PLAN_ORDER.md), fixed before any noisy run of the test.

  verify_blind.py classify VERIFY_FILE            prints one class per run, from the VERIFY lines only
  verify_blind.py score VERIFY_FILE TRUTH_FILE    compares, after the classification is written, with the truth

VERIFY line: "VERIFY name A:f1,f2,l1,l2 B:... Ra:... Rb:..." (f = fired at level 1 / level 2 of the sealed read).
State of a race cell (A, B): landed if it fires at level 2; in air if silent at both levels; intermediate if it
fires at level 1 only. State of an R port: written if it fires at level 2, blank if silent at level 2.
Classes: TIE (A, B landed; Ra, Rb blank); LATE_A / LATE_B (A, B landed; exactly one R port written: Rb written
means A won, Ra written means B won); WIN_A / WIN_B (the winner landed, the loser in air, the record on the
loser's side written, the other blank); INCOMPLETE (A, B in air; R blank); OTHER (anything else).
"""
import json
import sys


def parse(line):
    parts = line.split()
    assert parts[0] == "VERIFY", line
    name, out = parts[1], {}
    for p in parts[2:]:
        k, v = p.split(":")
        f1, f2 = v.split(",")[:2]
        out[k] = (f1 == "1", f2 == "1")
    return name, out


def cell(f):
    f1, f2 = f
    return "landed" if f2 else ("air" if not f1 else "intermediate")


def classify(r):
    A, B = cell(r["A"]), cell(r["B"])
    Ra, Rb = r["Ra"][1], r["Rb"][1]
    if A == B == "landed" and not Ra and not Rb:
        return "TIE"
    if A == B == "landed" and Rb and not Ra:
        return "LATE_A"
    if A == B == "landed" and Ra and not Rb:
        return "LATE_B"
    if A == "landed" and B == "air" and Rb and not Ra:
        return "WIN_A"
    if B == "landed" and A == "air" and Ra and not Rb:
        return "WIN_B"
    if A == B == "air" and not Ra and not Rb:
        return "INCOMPLETE"
    return "OTHER"


def expected(story):
    return {"tie": "TIE", "A_wins_late_loser": "LATE_A", "B_wins_late_loser": "LATE_B",
            "A_wins_loser_air": "WIN_A", "B_wins_loser_air": "WIN_B", "incomplete": "INCOMPLETE"}.get(story, "OTHER")


if __name__ == "__main__":
    if sys.argv[1] == "classify":
        for l in open(sys.argv[2]):
            if l.startswith("VERIFY"):
                n, r = parse(l)
                print(n, classify(r))
    elif sys.argv[1] == "score":
        cls = {}
        for l in open(sys.argv[2]):
            if l.startswith("VERIFY"):
                n, r = parse(l); cls[n] = classify(r)
        truth = {}
        for l in open(sys.argv[3]):
            if l.startswith("TRUTH"):
                _, n, js = l.split(" ", 2); truth[n] = json.loads(js)["story"]
        rows = [(n, truth[n], expected(truth[n]), cls[n]) for n in sorted(cls) if n in truth]
        ok = sum(1 for r in rows if r[2] == r[3])
        tl = [r for r in rows if r[1] == "tie" or r[1].endswith("late_loser")]
        cross = [r for r in tl if (r[1] == "tie") != (r[3] == "TIE")]
        n_tie = sum(1 for r in tl if r[1] == "tie"); n_late = len(tl) - n_tie
        acc_tl = sum(1 for r in tl if r[2] == r[3]) / len(tl) if tl else float("nan")
        verdict = ("inconclusive (fewer than 10 ties or 10 late-loser runs)" if min(n_tie, n_late) < 10 else
                   "R fails to keep the order" if (acc_tl < 0.9 or len(cross) >= 2) else "R keeps the order")
        print(json.dumps(dict(runs=len(rows), correct=ok, ties=n_tie, late_loser=n_late,
                              accuracy_tie_late=acc_tl, tie_late_confusions=len(cross), verdict=verdict,
                              wrong=[r for r in rows if r[2] != r[3]]), indent=1))
