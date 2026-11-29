"""Plan v5, the K3 level: what the sizes 60 / 32 / 53 give at K3, declared in advance. Development only.

  k3_sizes_v5.py LIST.txt XOR3_V5_ELIGIBLE_SEEDS

LIST.txt: one line per yield-lot instance, "K<nn> <TAG>_<seed> <eligible_K0> <room_K3>", read from
evidence/yield-lot-K<nn> dev/yield_lot/results/K<nn>/<TAG>_<seed>/D/prediction.json (read-only).
XOR3_V5_ELIGIBLE_SEEDS: the comma-separated XOR3 seeds of the lot eligible under the frozen v5 eligibility
(regress_eligibility.py; 13 on the lot).
A K3-counted instance: room_K3, and for XOR3 also the v5 eligibility (the decision of 2026-11-29). The sizes are not
changed: NOT1 60, ANDOR3 32, XOR3 53. Printed, per group: the lot's K3 count, its rate and its lower 90 % Wilson bound
L3 (yield_lot.wilson, z = 1.6449), N3 = ceil(5 / L3) (the sizing rule of PREDICTION.md §3, for information), the
expected K3 count at the size, and P(fewer than 5 counted) under the binomial, at the rate and at L3. For rehearsal 2
(R2): P(fewer than 3 K3-counted XOR3 among the first 20), which runs the complementary wave of 12, and P(fewer than 3
among all 32), which makes the result "not conclusive for XOR3 under noise".
"""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import yield_lot as Y  # noqa: E402

SIZES = dict(NOT1=60, ANDOR3=32, XOR3=53)
THRESHOLD_K3 = 5
SIZE_CEILING = 80


def below(k, n, p):
    """P(X < k), X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k))


def main(listing, xor3_v5):
    v5 = {int(x) for x in xor3_v5.split(",") if x}
    rows = [ln.split() for ln in Path(listing).read_text().splitlines() if ln.strip()]
    assert len(rows) == 56 and len({r[1] for r in rows}) == 56, "56 distinct yield-lot instances expected"
    out = {}
    for g, size in SIZES.items():
        rs = [r for r in rows if r[1].split("_")[0] == g]
        k = sum(1 for r in rs if r[3] == "True" and (g != "XOR3" or int(r[1].split("_")[1]) in v5))
        n = len(rs)
        p, L3 = k / n, Y.wilson(k, n)[0]
        n3 = math.ceil(THRESHOLD_K3 / L3) if L3 > 0 else None
        out[g] = dict(k3=k, n=n, rate=round(p, 4), L3=round(L3, 4), N3=n3,
                      K3_expected_established=n3 is not None and n3 <= SIZE_CEILING,
                      size=size, expected_counted=[round(size * p, 1), round(size * L3, 1)],
                      P_fewer_than_5=[round(below(THRESHOLD_K3, size, p), 4), round(below(THRESHOLD_K3, size, L3), 4)])
        if g == "XOR3":
            out[g]["rehearsal2"] = dict(
                P_wave_runs_fewer_than_3_of_20=[round(below(3, 20, p), 4), round(below(3, 20, L3), 4)],
                P_not_conclusive_fewer_than_3_of_32=[round(below(3, 32, p), 4), round(below(3, 32, L3), 4)])
    out["note"] = "pairs: [at the lot rate, at its lower 90 % Wilson bound]"
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
