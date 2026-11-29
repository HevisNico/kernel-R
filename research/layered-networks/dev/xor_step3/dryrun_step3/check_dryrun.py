"""XOR step 3 DRY RUN check: compare analyze_step3.py's output on the FABRICATED set with EXPECTED.json (written by hand).

  check_dryrun.py EXPECTED.json ACTUAL_RESULTS_FABRICATED.json

Exact comparison of the control tally and flagged cells, and of every owner-table field listed in EXPECTED.json, for
both analyses and the four variants. Prints each difference; exit 1 if any.
"""
import json
import sys

FIELDS = ["readings", "calls", "missing_readings", "issued_not_verified", "cells_with_F_call", "cells_with_s_call",
          "cells_with_abstentions_only", "cells_with_at_least_one_error", "error_cells", "s_calls_right_over_verified",
          "F_calls_right_over_verified"]
E = json.load(open(sys.argv[1]))
A = json.load(open(sys.argv[2]))
diffs, n = [], 0


def cmp(path, e, a):
    global n
    n += 1
    if e != a:
        diffs.append(f"{path}: expected {json.dumps(e)} actual {json.dumps(a)}")


cmp("control.tally", E["control"]["tally"], A["control"]["tally"])
cmp("control.flagged_cells", E["control"]["flagged_cells"], A["control"]["flagged_cells"])
for an, vs in E["owner_table"].items():
    assert set(vs) == set(A["owner_table"][an]), (an, sorted(A["owner_table"][an]))
    for v, ev in vs.items():
        av = A["owner_table"][an][v]
        cmp(f"{an}.{v}.cells", ev["cells"], av["cells"])
        cmp(f"{an}.{v}.excluded", ev["excluded"], av["excluded"])
        assert set(ev["ranges"]) == set(av["ranges"])
        for g, row in ev["ranges"].items():
            for f, x in zip(FIELDS, row, strict=True):
                cmp(f"{an}.{v}.{g}.{f}", x, av["ranges"][g][f])
        for c, d in ev["criterion_inputs"].items():
            for f, x in d.items():
                cmp(f"{an}.{v}.criterion.{c}.{f}", x, av["criterion_inputs"][c][f])
print(f"{n} fields compared, {len(diffs)} differences")
for d in diffs:
    print("  DIFF", d)
sys.exit(1 if diffs else 0)
