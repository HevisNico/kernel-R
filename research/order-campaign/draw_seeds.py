"""Seed draw of the race-order campaign (v6's rule, campaign-v6/PREDICTION.md A.7, with one group).

  draw_seeds.py excluded OUT.json [EXTRA.json ...]   builds the exclusion list from the repository at HEAD
  draw_seeds.py draw COMMIT LABEL COUNT EXCLUDED.json OUT.json

Exclusion list: every integer found in any JSON file under research/ in the commit's tree (a deliberately wide net:
it holds every seed and every noise seed already published, and other numbers, which only remove candidates),
plus the seeds of this campaign's development (DEV_SEEDS) and of any EXTRA.json ({"seeds": [...]}, e.g. a rehearsal
simulated under a superseded freeze).
Draw: for k = 0, 1, 2, ..., H = SHA-256(commit + "|" + label + "|ORDER|" + str(k)) read as a big-endian integer;
candidate S = 10000 + (H mod 90000). S is kept if it is not in the exclusion list, not already kept, and none of its
noise seeds 100 S + 60 + n (n = 1..9) is in the list. The first COUNT kept seeds are the draw, in order.
"""
import hashlib
import json
import subprocess
import sys

DEV_SEEDS = [56047, 61001, 61003]        # exploration (PR 211) and the campaign's code checks
NOISE = range(1, 10)


def ints(x):
    if isinstance(x, bool):
        return
    if isinstance(x, int):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from ints(v)
    elif isinstance(x, list):
        for v in x:
            yield from ints(v)


def build_excluded(commit, extra):
    files = subprocess.run(["git", "ls-tree", "-r", "--name-only", commit, "research/"], capture_output=True,
                           text=True, check=True).stdout.split()
    seen = set(DEV_SEEDS)
    for f in files:
        if f.endswith(".json"):
            blob = subprocess.run(["git", "show", f"{commit}:{f}"], capture_output=True, check=True).stdout
            try:
                seen.update(ints(json.loads(blob)))
            except ValueError:
                pass
    for e in extra:
        seen.update(json.load(open(e))["seeds"])
    seeds = sorted(s for s in seen if s >= 0)
    return dict(format="order-campaign-excluded/1", commit=commit, count=len(seeds),
                sha256=hashlib.sha256(json.dumps(seeds).encode()).hexdigest(), seeds=seeds)


def draw(commit, label, count, excluded):
    ex, kept, k = set(excluded), [], 0
    while len(kept) < count:
        h = int.from_bytes(hashlib.sha256(f"{commit}|{label}|ORDER|{k}".encode()).digest(), "big")
        s = 10000 + h % 90000
        if s not in ex and s not in kept and not any(100 * s + 60 + n in ex for n in NOISE):
            kept.append(s)
        k += 1
    return dict(format="order-campaign-draw/1", commit=commit, label=label, candidates_tried=k, seeds=kept,
                excluded_sha256=hashlib.sha256(json.dumps(sorted(ex)).encode()).hexdigest())


if __name__ == "__main__":
    if sys.argv[1] == "excluded":
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        res = build_excluded(head, sys.argv[3:])
        json.dump(res, open(sys.argv[2], "w"))
        print("EXCLUDED", res["count"], res["sha256"])
    elif sys.argv[1] == "draw":
        commit, label, count = sys.argv[2], sys.argv[3], int(sys.argv[4])
        assert len(commit) == 40, "the full 40-hex commit"
        res = draw(commit, label, count, json.load(open(sys.argv[5]))["seeds"])
        json.dump(res, open(sys.argv[6], "w"), indent=1)
        print("DRAW", label, res["seeds"])
