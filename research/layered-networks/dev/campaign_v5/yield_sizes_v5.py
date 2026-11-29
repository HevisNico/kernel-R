"""Plan v5 sizes from the yield lot. K0 only, the yield-lot rule; XOR3 with the v5 eligibility. Development only.

  yield_sizes_v5.py LIST.txt XOR3_ELIGIBLE_COUNT

LIST.txt: one line per yield-lot instance, "K<nn> <TAG>_<seed> <eligible_K0> <status>", read from
evidence/yield-lot-K<nn> dev/yield_lot/results/K<nn>/<TAG>_<seed>/D/prediction.json (read-only).
XOR3_ELIGIBLE_COUNT: the v5 count from regress_eligibility.py (13 on the lot).
The rule is YIELD_LOT_RULE_2.md §4:
- L0 = the lower end of the 90 % Wilson interval, z = 1.6449, from yield_lot.wilson (imported);
- N0 = ceil(20 / L0) for ANDOR3 and XOR3;
- NOT1 = 60 always (YIELD_LOT_RULE_2.md:109).
The formula's N0 for NOT1 is printed for information only. The 280 core-h ceiling is not checked here.
"""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import yield_lot as Y  # noqa: E402

EXPECT = dict(ANDOR3=24, XOR3=24, NOT1=8)


def main(listing, xor3_v5):
    rows = [ln.split() for ln in Path(listing).read_text().splitlines() if ln.strip()]
    names = [r[1] for r in rows]
    assert len(names) == len(set(names)) == 56, "56 distinct yield-lot instances expected"
    assert all(r[3] == "done" for r in rows), "every stage D done"
    out = {}
    for g, n_exp in EXPECT.items():
        rs = [r for r in rows if r[1].split("_")[0] == g]
        assert len(rs) == n_exp, (g, len(rs))
        k = sum(r[2] == "True" for r in rs)
        if g == "XOR3":
            out["XOR3_K0_only"] = dict(k=k, n=len(rs), L0=Y.wilson(k, len(rs))[0], N0=math.ceil(20 / Y.wilson(k, len(rs))[0]),
                                       note="information: K0 alone, without the v5 clause")
            k = int(xor3_v5)
        L0 = Y.wilson(k, len(rs))[0]
        out[g] = dict(k=k, n=len(rs), L0=L0, N0_formula=math.ceil(20 / L0),
                      N=60 if g == "NOT1" else math.ceil(20 / L0))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
