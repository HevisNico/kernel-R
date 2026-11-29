"""XOR step 3: the exclusion set E' and the seed draw (PLAN_STEP3.md §1, approved, public at 5edd3367). Development only.

  draw_step3.py EXCLUDED_STEP2.json DRAW_STEP2.json EXCLUDED_STEP3.json DRAW_STEP3.json

E' = the seeds of EXCLUDED_STEP2.json (sha256 1bf4ef05...9737, 48 534 numbers) U the 10 step-2 seeds of DRAW_STEP2.json
U their 40 noise seeds 10*S + n (n = 0..3). It must have 48 584 elements.
S_k = 10000 + (H_k mod 90000), H_k = SHA-256 of the ASCII string "kernel-R|xor-step2|XOR3|<k>" read as a big-endian
integer, k = 17, 18, ... (DRAW_STEP2.json: 17 candidates tried, k = 0..16). S_k is rejected if S_k is in E', if any
10*S_k + n (n = 0..3) is in E', or if already accepted (the same rules as draw_step2.py). The first N = 20 accepted
seeds, in draw order. Draw index i = 0..19 goes to helper H((i mod 5) + 1).
Deterministic: the same inputs give the same E' bytes and the same draw (only computed_utc differs).
"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

N, LO, SPAN, K0 = 20, 10000, 90000, 17
E2_SHA = "1bf4ef05693b2ba4752bc4c79f3386bff7242039105d545f213288dee1679737"
APPROVAL = ("approved by the owner in the coordinator's session; approved plan public at 2026-11-29T06:15:09Z as "
            "5edd3367 (PLAN_STEP3.md 49a9656f…; reviewed text 8dd71314…, first public at 06:09:31Z as 0b051ac8)")


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


e2_p, d2_p, e3_p, d3_p = map(Path, sys.argv[1:5])
assert sha(e2_p.read_bytes()) == E2_SHA, "EXCLUDED_STEP2.json is not the published file"
ex = json.loads(e2_p.read_text())
assert sha(canon(ex["seeds"])) == ex["seeds_sha256"] and ex["count"] == len(ex["seeds"]) == 48534
d2 = json.loads(d2_p.read_text())
assert d2["candidates_tried"] == K0
step2 = [x["seed"] for x in d2["seeds"]]
noise2 = [n for x in d2["seeds"] for n in x["noise_seeds"]]
assert len(step2) == 10 and len(noise2) == 40 and all(n // 10 == x["seed"] for x in d2["seeds"] for n in x["noise_seeds"])
E2 = set(ex["seeds"])
added = sorted(set(step2) | set(noise2))
assert len(added) == 50 and not (E2 & set(added))
E = sorted(E2 | set(added))
assert len(E) == 48584
e3 = dict(format="xor-step3-excluded/1",
          rule="E' = EXCLUDED_STEP2.json seeds U the 10 step-2 seeds U their 40 noise seeds (PLAN_STEP3.md §1)",
          sources=dict(excluded_step2=dict(file=e2_p.name, sha256=E2_SHA, count=48534),
                       draw_step2=dict(file=d2_p.name, sha256=sha(d2_p.read_bytes()))),
          added=added, count=len(E), seeds=E, seeds_sha256=sha(canon(E)))
e3_bytes = canon(e3)
e3_p.write_bytes(e3_bytes)

Eset = set(E)
seeds, rejected, k = [], [], K0
while len(seeds) < N:
    s = LO + int.from_bytes(hashlib.sha256(f"kernel-R|xor-step2|XOR3|{k}".encode("ascii")).digest(), "big") % SPAN
    why = []
    if s in Eset:
        why.append("S in E'")
    why += [f"noise seed {10 * s + n} in E'" for n in range(4) if 10 * s + n in Eset]
    if s in {x[1] for x in seeds}:
        why.append("already accepted")
    if why:
        rejected.append(dict(k=k, seed=s, why=why))
    else:
        seeds.append((k, s))
    k += 1
out = dict(format="xor-step3-draw/1", rule=__doc__.split("\n\n", 1)[1].strip(), plan_approval=APPROVAL,
           computed_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           draw_script=dict(file=Path(__file__).name, sha256=sha(Path(__file__).read_bytes())),
           excluded=dict(file=e3_p.name, file_sha256=sha(e3_bytes), seeds_sha256=e3["seeds_sha256"], count=len(E)),
           first_k=K0, last_k_examined=k - 1, candidates_examined=k - K0, rejected=rejected,
           seeds=[dict(index=i, k=kk, seed=s, noise_seeds=[10 * s + n for n in range(4)], helper=f"H{(i % 5) + 1}")
                  for i, (kk, s) in enumerate(seeds)])
d3_p.write_bytes(canon(out))
print("E'", len(E), "| examined k =", K0, "..", k - 1, "|", len(rejected), "rejected |",
      [(d["index"], d["k"], d["seed"], d["helper"]) for d in out["seeds"]])
