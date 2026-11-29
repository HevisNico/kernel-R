"""XOR step 3: the owner's label on 43683 c1_1 (owner decision 2026-11-29T09:16:18Z, before any replay). Development only.

  flag_step3.py PREDICTION_STEP3.json

Rewrites PREDICTION_STEP3.json in place, canonical JSON as before. The input must be the seal of f446b5ee
(sha256 69090fe8...). Adds exactly two fields, "flag" and "flag_note", to every entry of seed 43683, cell c1_1 in
"calibration", "control", "readings" and "complement" (1 + 1 + 24 + 2 = 28 entries). Nothing else changes: the cell
keeps its prediction and stays in the primary and the secondary analyses; PLAN_STEP3.md §2 is not changed.
"""
import hashlib
import json
import sys
from pathlib import Path

SEAL_SHA = "69090fe8041d0f4e770b683b9bc8d15e7526efd49cc009ada42e4fda6d3343b4"
CELL = (43683, "c1_1")
FLAG = "need1_third_read_is_second_F"
NOTE = ('need = {"0": 1}: the cell first fires F at the second read, so the third read (slot 2, T + 2.4 / 2.4 us), '
        'which gives m_cal, is its second F read, not its first; kept in both analyses, PLAN_STEP3.md §2 unchanged.')


def canon(o):
    return (json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


p = Path(sys.argv[1])
b = p.read_bytes()
assert hashlib.sha256(b).hexdigest() == SEAL_SHA, "not the sealed PREDICTION_STEP3.json of f446b5ee"
P = json.loads(b)
assert canon(P) == b
n = {}
for part in ("calibration", "control", "readings", "complement"):
    n[part] = 0
    for x in P[part]:
        if (x["seed"], x["cell"]) == CELL:
            assert "flag" not in x and "flag_note" not in x
            x["flag"], x["flag_note"] = FLAG, NOTE
            n[part] += 1
cal = [x for x in P["calibration"] if (x["seed"], x["cell"]) == CELL][0]
assert cal["need"] == {"0": 1} and cal["m_cal_ns"] == 396 and cal["analyses"] == ["primary", "secondary"]
assert n == dict(calibration=1, control=1, readings=24, complement=2), n
p.write_bytes(canon(P))
print("flagged", n, "| sha256", hashlib.sha256(canon(P)).hexdigest())
