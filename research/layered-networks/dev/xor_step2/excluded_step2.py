"""XOR step 2: the exclusion set E (PLAN_STEP2.md §1). Development only.

  excluded_step2.py FREEZE_LN SCAN_REPO REFS_TO_SCAN.txt XOR_STEP1_EXTRA.json OUT.json SKIPPED.txt

E = (1) the frozen EXCLUDED.json of the freeze 5d02acce
  ∪ (2) a rescan, by draw_seeds.py's own rule (its LINE regex and numbers()), of every origin ref that is new or whose
        tip differs from EXCLUDED.json's record. Each tip was fetched by name with --depth=1 --filter=blob:limit=5m, so
        blobs over 5 MB are absent; they are listed in SKIPPED.txt with their ref and path. Text detection is git's -I:
        a blob with a NUL byte in its first 8000 bytes is binary and skipped, as `git grep -I` does.
  ∪ (3) the explicit seeds given in XOR_STEP1_EXTRA.json (rehearsal-1 XOR3 seeds) and their noise seeds 10S+0..3.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

FREEZE_LN, REPO, REFS, EXTRA, OUT, SKIPPED = map(Path, sys.argv[1:7])
sys.path.insert(0, str(FREEZE_LN))
import draw_seeds as D  # noqa: E402

frozen = json.loads((FREEZE_LN / "EXCLUDED.json").read_text())
assert hashlib.sha256(D.canon(frozen["seeds"])).hexdigest() == frozen["seeds_sha256"]


def git(*a, inp=None):
    return subprocess.run(["git", "-C", str(REPO), *a], input=inp, capture_output=True, check=True).stdout


refs = [l.split() for l in REFS.read_text().splitlines() if l.strip()]
found_all, per_ref, skipped, seen_tips = set(), {}, [], {}
for name, tip in refs:
    got = git("rev-parse", f"refs/remotes/origin/{name}").decode().strip()
    assert got == tip, (name, got, tip)
    if tip in seen_tips:
        per_ref[name] = dict(tip=tip, same_tree_as=seen_tips[tip])
        continue
    seen_tips[tip] = name
    items = [l.split("\t") for l in git("ls-tree", "-r", "--full-tree", tip).decode().splitlines()]
    blobs = [(meta.split()[2], path) for meta, path in items if meta.split()[1] == "blob"]
    check = git("cat-file", "--batch-check", inp="\n".join(b for b, _ in blobs).encode() + b"\n").decode().splitlines()
    present = []
    for (sha, path), line in zip(blobs, check):
        if line.endswith("missing"):
            skipped.append(f"{name}\t{tip}\t{path}\t{sha}")
        else:
            present.append((sha, path))
    found, nbin = set(), 0
    for sha, path in present:
        data = git("cat-file", "blob", sha)
        if b"\0" in data[:8000]:
            nbin += 1
            continue
        for line in data.decode("utf-8", errors="replace").splitlines():
            if D.LINE.search(line):
                found |= D.numbers(line)
    found_all |= found
    per_ref[name] = dict(tip=tip, files=len(blobs), skipped_over_5MB=len(blobs) - len(present), binary_skipped=nbin,
                         numbers=len(found))
extra = json.loads(EXTRA.read_text())
explicit = set()
for s in extra["seeds"]:
    explicit |= {s} | {10 * s + n for n in range(4)}
seeds = sorted(set(frozen["seeds"]) | found_all | explicit)
out = dict(format="xor-step2-excluded/1", rule=__doc__.split("\n\n", 1)[1].strip(),
           frozen=dict(file="EXCLUDED.json of 5d02acce", count=frozen["count"], seeds_sha256=frozen["seeds_sha256"]),
           rescan=dict(refs=per_ref, numbers=len(found_all), new_vs_frozen=len(found_all - set(frozen["seeds"]))),
           explicit=dict(source=extra["source"], seeds=sorted(extra["seeds"]), with_noise=sorted(explicit)),
           skipped=dict(file=SKIPPED.name, count=len(skipped)),
           count=len(seeds), seeds=seeds, seeds_sha256=hashlib.sha256(D.canon(seeds)).hexdigest(),
           excluded_fraction_of_draw_range=D.excluded_fraction(dict(seeds=seeds)))
OUT.write_bytes(D.canon(out))
SKIPPED.write_text("# ref\ttip\tpath\tblob (absent: over the 5 MB fetch limit, not scanned)\n" + "\n".join(skipped) + "\n")
print(json.dumps({k: out[k] for k in ("count", "seeds_sha256", "excluded_fraction_of_draw_range")}),
      "rescan numbers", len(found_all), "new", out["rescan"]["new_vs_frozen"], "skipped", len(skipped))
