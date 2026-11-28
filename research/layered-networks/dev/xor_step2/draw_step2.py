"""XOR step 2: the seed draw (PLAN_STEP2.md §1 and §8, published at cc9db43c). Development only.

  draw_step2.py EXCLUDED_STEP2.json DRAW_STEP2.json

S_k = 10000 + (H_k mod 90000), H_k = SHA-256 of the ASCII string "kernel-R|xor-step2|XOR3|<k>" read as a big-endian
integer, k = 0, 1, 2, ... S_k is rejected if S_k is in E, if any 10*S_k + n (n = 0..3) is in E, or if already accepted.
The first N = 10 accepted seeds, in draw order. Draw index i = 0..9 goes to helper H((i mod 5) + 1).
Deterministic: the same E gives the same bytes.
"""
import hashlib
import json
import sys
from pathlib import Path

N, LO, SPAN = 10, 10000, 90000


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


src = Path(sys.argv[1])
ex = json.loads(src.read_text())
assert hashlib.sha256(canon(ex["seeds"])).hexdigest() == ex["seeds_sha256"]
E = set(ex["seeds"])
seeds, rejected, k = [], [], 0
while len(seeds) < N:
    s = LO + int.from_bytes(hashlib.sha256(f"kernel-R|xor-step2|XOR3|{k}".encode("ascii")).digest(), "big") % SPAN
    why = []
    if s in E:
        why.append("S in E")
    why += [f"noise seed {10 * s + n} in E" for n in range(4) if 10 * s + n in E]
    if s in seeds:
        why.append("already accepted")
    if why:
        rejected.append(dict(k=k, seed=s, why=why))
    else:
        seeds.append(s)
    k += 1
out = dict(format="xor-step2-draw/1", rule=__doc__.split("\n\n", 1)[1].strip(),
           excluded=dict(file=src.name, file_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                         seeds_sha256=ex["seeds_sha256"], count=ex["count"]),
           candidates_tried=k, rejected=rejected,
           seeds=[dict(index=i, seed=s, noise_seeds=[10 * s + n for n in range(4)], helper=f"H{(i % 5) + 1}")
                  for i, s in enumerate(seeds)])
Path(sys.argv[2]).write_bytes(canon(out))
print(k, "tried;", len(rejected), "rejected;", [(d["index"], d["seed"], d["helper"]) for d in out["seeds"]])
