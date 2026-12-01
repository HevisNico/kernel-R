"""Campaign v6: the group sizes by the written rule of campaign-v6/PREDICTION.md A.1, and the figures of A.6.

  python -B sizes_v6.py            prints the sizes, the rule's probabilities and the A.6 table as JSON

The rule (A.1): for each group, the smallest N such that, with every prediction right, P(fewer eligible instances than
the group's K0 threshold) <= 5 % at L0, the lower end of the 90 % Wilson interval (z = 1.6449, yield_lot.wilson) of
the yield lot's eligible rate. Binomial; it assumes no eligible instance is lost to an interruption or an arrival out
of range. NOT1 is fixed at 60, above the rule's value.

The yield lot's counts (A.1): eligible at K0 (XOR3: under the v6 eligibility, A.2) and K3 candidates (eligible and
room_K3), on its 56 development seeds. The K3 counts are those A.6 used at 60 / 32 / 53; check_old() reproduces A.6's
earlier figures from them, so the inputs are the same.
"""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from yield_lot import wilson  # noqa: E402

ALPHA = 0.05
THRESHOLD = dict(K0=dict(NOT1=30, ANDOR3=20, XOR3=20), K3=5)
LOT = dict(NOT1=dict(n=8, eligible=8, k3=5), ANDOR3=dict(n=24, eligible=19, k3=3), XOR3=dict(n=24, eligible=13, k3=6))
FIXED = dict(NOT1=60)
N_MAX = 1000


def p_below(n, p, t):
    """P(X < t) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(min(t, n + 1)))


def rule_n(p, t, alpha=ALPHA):
    """The smallest N with P(Binomial(N, p) < t) <= alpha."""
    for n in range(t, N_MAX):
        if p_below(n, p, t) <= alpha:
            return n
    raise SystemExit("no N below N_MAX")


def sizes():
    out = {}
    for g, c in LOT.items():
        l0 = wilson(c["eligible"], c["n"])[0]
        t = THRESHOLD["K0"][g]
        n = rule_n(l0, t)
        size = FIXED.get(g, n)
        out[g] = dict(lot=f"{c['eligible']}/{c['n']}", L0=round(l0, 4), threshold=t, rule_N=n,
                      p_at_rule_N=p_below(n, l0, t), p_at_rule_N_minus_1=p_below(n - 1, l0, t), size=size,
                      p_at_size=p_below(size, l0, t), fixed_above_rule=g in FIXED)
    return out


def a6(n_of):
    """A.6: P(not established at K0 | every prediction right) at the lot's point rate and at L0, and with one eligible
    instance lost; at K3, the expected candidates and P(fewer than 5), at the point rate and at the Wilson lower end."""
    out = {}
    for g, c in LOT.items():
        n, t = n_of[g], THRESHOLD["K0"][g]
        p0, l0 = c["eligible"] / c["n"], wilson(c["eligible"], c["n"])[0]
        p3, l3 = c["k3"] / c["n"], wilson(c["k3"], c["n"])[0]
        out[g] = dict(N=n, K0_not_established=dict(point=p_below(n, p0, t), lower=p_below(n, l0, t)),
                      K0_not_established_one_lost=dict(point=p_below(n - 1, p0, t), lower=p_below(n - 1, l0, t)),
                      K3_expected=dict(point=n * p3, lower=n * l3),
                      K3_fewer_than_5=dict(point=p_below(n, p3, THRESHOLD["K3"]), lower=p_below(n, l3, THRESHOLD["K3"])))
    return out


def check_old():
    """A.6 at 60 / 32 / 53, as the text stated it before the sizes changed (rounded as there)."""
    o = a6(dict(NOT1=60, ANDOR3=32, XOR3=53))
    want = dict(ANDOR3=(0.009, 0.40, 4.0, 1.6, 0.63, 0.98), XOR3=(0.006, 0.44, 13.2, 7.2, 0.001, 0.139))
    for g, (a, b, e, el, f, fl) in want.items():
        x = o[g]
        got = (x["K0_not_established"]["point"], x["K0_not_established"]["lower"], x["K3_expected"]["point"],
               x["K3_expected"]["lower"], x["K3_fewer_than_5"]["point"], x["K3_fewer_than_5"]["lower"])
        tol = (0.0015, 0.015, 0.06, 0.06, 0.01, 0.01)
        if any(abs(u - v) > w for u, v, w in zip(got, (a, b, e, el, f, fl), tol)):
            raise SystemExit(f"the lot's counts do not reproduce A.6's earlier {g} figures: {got}")
    return True


def main():
    check_old()
    s = sizes()
    n_of = {g: v["size"] for g, v in s.items()}
    print(json.dumps(dict(alpha=ALPHA, sizes=s, total=sum(n_of.values()), a6=a6(n_of)), indent=1, sort_keys=True))
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
