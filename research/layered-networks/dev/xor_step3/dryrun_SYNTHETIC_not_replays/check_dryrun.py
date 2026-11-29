"""XOR step 3 DRY RUN check: compare analyze_step3.py's output on a FABRICATED set with hand-written EXPECTED files.

  check_dryrun.py ACTUAL_RESULTS_FABRICATED.json EXPECTED.json [EXPECTED_more.json ...]

Exact comparison of every field an EXPECTED file lists: unmatched_replay_observations; the control tally and flagged cells; per analysis and variant,
"cells", "excluded", the range rows (a list = every field in FIELDS order; a dict = only the fields given), the
criterion inputs (the fields given), and "near_threshold" (compared as sets of rows, predicted margin rounded to 0.01).
Also checks, for every analysis and variant, that "reading_rule" names the reference. Prints each difference; exit 1
if any.
"""
import json
import sys

FIELDS = ["readings", "calls", "missing_readings", "issued_not_verified", "cells_with_F_call", "cells_with_s_call",
          "cells_with_abstentions_only", "cells_with_at_least_one_error", "error_cells", "s_calls_right_over_verified",
          "F_calls_right_over_verified"]
A = json.load(open(sys.argv[1]))
diffs, n = [], 0


def cmp(path, e, a):
    global n
    n += 1
    if e != a:
        diffs.append(f"{path}: expected {json.dumps(e)} actual {json.dumps(a)}")


cmp("reading_rule names the reference", True, "reference_all_cells\" is the REFERENCE" in A["reading_rule"])
for ep in sys.argv[2:]:
    E = json.load(open(ep))
    if "unmatched_replay_observations" in E:
        cmp(f"{ep}:unmatched_replay_observations", E["unmatched_replay_observations"], A["unmatched_replay_observations"])
    if "control" in E:
        cmp(f"{ep}:control.tally", E["control"]["tally"], A["control"]["tally"])
        cmp(f"{ep}:control.flagged_cells", E["control"]["flagged_cells"], A["control"]["flagged_cells"])
    for an, vs in E.get("owner_table", {}).items():
        for v, ev in vs.items():
            av = A["owner_table"][an][v]
            pre = f"{ep}:{an}.{v}"
            for f in ("cells", "excluded"):
                if f in ev:
                    cmp(f"{pre}.{f}", ev[f], av[f])
            for g, row in ev.get("ranges", {}).items():
                pairs = zip(FIELDS, row, strict=True) if isinstance(row, list) else row.items()
                for f, x in pairs:
                    cmp(f"{pre}.{g}.{f}", x, av["ranges"][g][f])
            for c, d in ev.get("criterion_inputs", {}).items():
                for f, x in d.items():
                    cmp(f"{pre}.criterion.{c}.{f}", x, av["criterion_inputs"][c][f])
            if "near_threshold" in ev:
                act = sorted([x["seed"], x["cell"], x["part"], x["sep_us"], x["order"], x["call"],
                              round(x["predicted_margin_ns"], 2), x["observed_symbol"], x["observed_signed_margin_ns"]]
                             for x in av["near_threshold"])
                cmp(f"{pre}.near_threshold", sorted(ev["near_threshold"]), act)
print(f"{n} fields compared, {len(diffs)} differences")
for d in diffs:
    print("  DIFF", d)
sys.exit(1 if diffs else 0)
