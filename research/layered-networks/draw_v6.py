"""Campaign v6: the seed draw, the split over the machines, and the draw check (campaign-v6/PREDICTION.md, §1 and A.7).

  draw_v6.py draw MODE COMMIT EXCLUDED.json OUT.json      MODE: rehearsal2 or campaign; COMMIT: the 40-hex seed commit
  draw_v6.py check MODE REPO SEED_COMMIT DRAW_COMMIT      recompute from the commits, refuse if it differs (exit 1)
  draw_v6.py plans DRAW.json TEMPLATE.json BASE OUTDIR [K01,K06]   each machine's plan (campaign.py's PLAN), BASE the
                                                          draw-result commit

The rule (A.7):
- group by group, in the fixed order NOT1, ANDOR3, XOR3, for k = 0, 1, 2, ...:
  H = SHA-256(commit + "|" + label + "|" + group + "|" + str(k)), read as a big-endian integer;
  candidate S = 10 000 + (H mod 90 000). This is draw_seeds.draw's formula at 5d02acce, with the commit and the label
  in place of the beacon and the round;
- a candidate is kept if it is not in the exclusion list, not already kept in any group, and none of 10 S + j,
  j = 0 to 3, is in the list (draw_seeds.draw's test);
- the first kept seeds of each group are its seeds, in draw order.
The split: within each group, seeds are dealt in draw order to K01 ... K15, one machine at a time in turn; when the
group changes, dealing continues from the next machine. The D4 sample is the 6th, 12th, ... instance of each group in
draw order (A.9). The retention list is every XOR3 N0 (§3).

The exclusion list is a file inside the seed commit; the draw result is published in the commit that follows it.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LO, SPAN = 10000, 90000                     # draw_seeds.LO, draw_seeds.SPAN
GROUP_ORDER = ("NOT1", "ANDOR3", "XOR3")    # draw_seeds.GROUP_ORDER
MACHINES = tuple(f"K{i:02d}" for i in range(1, 16))
SIZES = dict(rehearsal2=dict(NOT1=6, ANDOR3=6, XOR3=32), campaign=dict(NOT1=60, ANDOR3=39, XOR3=69))   # A.1, sizes_v6.py
LABELS = dict(rehearsal2="kernel-R campaign v6 rehearsal 2", campaign="kernel-R campaign v6")
SPECS = dict(NOT1="specs/not1.json", ANDOR3="specs/andor3.json", XOR3="specs/xor3.json")
D4_EVERY = 6
FORMAT = "campaign-v6-draw/1"
EXCLUDED_FORMAT = "campaign-v6-excluded/1"
# the files, by mode: the exclusion list inside the seed commit, the draw result in the commit that follows it
EXCLUDED_PATH = dict(rehearsal2="research/layered-networks/campaign-v6/EXCLUDED_REHEARSAL2.json",
                     campaign="research/layered-networks/campaign-v6/EXCLUDED_CAMPAIGN.json")
DRAW_PATH = dict(rehearsal2="research/layered-networks/campaign-v6/DRAW_REHEARSAL2.json",
                 campaign="research/layered-networks/campaign-v6/DRAW_CAMPAIGN.json")


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def candidate(prefix, label, group, k):
    """draw_seeds.draw's two lines: S = LO + (H mod SPAN), H the big-endian SHA-256 of "<prefix>|<label>|<group>|<k>"."""
    h = int.from_bytes(hashlib.sha256(f"{prefix}|{label}|{group}|{k}".encode()).digest(), "big")
    return LO + h % SPAN


def excluded_test(s, ex):
    """draw_seeds.draw's test: S is rejected if it, or one of 10 S + j (j = 0..3), is in the list."""
    return s in ex or any(10 * s + j in ex for j in range(4))


def draw_core(prefix, label, excluded, sizes):
    """{group: [seeds in draw order]}, and the candidates tried per group."""
    ex, drawn, groups, tried = set(excluded), set(), {}, {}
    for g in GROUP_ORDER:
        if g not in sizes:
            continue
        out, k = [], 0
        while len(out) < sizes[g]:
            s = candidate(prefix, label, g, k)
            k += 1
            if s in drawn or excluded_test(s, ex):
                continue
            out.append(s)
            drawn.add(s)
        groups[g], tried[g] = out, k
    return groups, tried


def split(groups):
    """{machine: {group: [seeds]}}: within each group, in draw order, one machine at a time in turn; the next group
    starts at the machine after the one that took the previous group's last seed."""
    out, at = {m: {} for m in MACHINES}, 0
    for g in GROUP_ORDER:
        for s in groups.get(g, []):
            out[MACHINES[at % len(MACHINES)]].setdefault(g, []).append(s)
            at += 1
    return out


def d4_audit(groups):
    """{group: [seeds]}: the 6th, 12th, ... instance of each group in draw order."""
    return {g: [s for i, s in enumerate(v, 1) if i % D4_EVERY == 0] for g, v in groups.items()}


def load_excluded(b):
    x = json.loads(b)
    if x.get("format") != EXCLUDED_FORMAT or not isinstance(x.get("seeds"), list):
        raise SystemExit(f"refused: the exclusion list is not {EXCLUDED_FORMAT}")
    seeds = x["seeds"]
    if any(not isinstance(s, int) or isinstance(s, bool) or s < 0 for s in seeds) or seeds != sorted(set(seeds)):
        raise SystemExit("refused: the exclusion list's seeds are not sorted distinct non-negative integers")
    return set(seeds)


def draw(mode, commit, excluded_bytes):
    """The draw result of MODE from the 40-hex COMMIT and the exclusion list's bytes (as held in that commit)."""
    if mode not in SIZES:
        raise SystemExit(f"refused: mode {mode!r}")
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        raise SystemExit(f"refused: {commit!r} is not a full 40-hex commit hash")
    ex = load_excluded(excluded_bytes)
    groups, tried = draw_core(commit, LABELS[mode], ex, SIZES[mode])
    allseeds = [s for v in groups.values() for s in v]
    if len(set(allseeds)) != len(allseeds) or any(excluded_test(s, ex) for s in allseeds):
        raise SystemExit("refused: the drawn seeds are not distinct, or one of them or of their noise seeds is excluded")
    machines = split(groups)
    audit = d4_audit(groups)
    plans = {}
    for m, gs in machines.items():
        plans[m] = {g: dict(seeds=v, d4_audit=[s for s in v if s in audit[g]], spec=SPECS[g]) for g, v in gs.items()}
    return dict(format=FORMAT, mode=mode, label=LABELS[mode], seed_commit=commit, sizes=SIZES[mode], groups=groups,
                candidates_tried=tried, d4_audit=audit, machines=plans,
                excluded_sha256=hashlib.sha256(excluded_bytes).hexdigest(), excluded_count=len(ex),
                retention="the raw trace of every XOR3 N0",
                zero_noise_case=dict(group="XOR3", seed=groups["XOR3"][0], machine=machine_of(machines, "XOR3",
                                                                                               groups["XOR3"][0]))
                if mode == "rehearsal2" else None)


def machine_of(machines, group, seed):
    return next(m for m, gs in machines.items() if seed in gs.get(group, []))


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True)
    if r.returncode:
        raise SystemExit(f"refused: git {' '.join(a)}: {r.stderr.decode().strip()[-300:]}")
    return r.stdout


def check(mode, repo, seed_commit, draw_commit):
    """The draw check (A.12): the draw commit's only parent is the seed commit; the exclusion list is read INSIDE the
    seed commit; the draw recomputed from them equals the published draw result byte for byte. Returns (ok, why)."""
    parents = git(repo, "rev-list", "--parents", "-n", "1", draw_commit).decode().split()[1:]
    if parents != [seed_commit]:
        return False, f"the draw commit's parents are {parents}, not the seed commit {seed_commit}"
    try:
        exb = git(repo, "show", f"{seed_commit}:{EXCLUDED_PATH[mode]}")
        want = canon(draw(mode, seed_commit, exb))
        got = git(repo, "show", f"{draw_commit}:{DRAW_PATH[mode]}")
    except SystemExit as e:
        return False, str(e)
    if got != want:
        return False, "the published draw result differs from the draw recomputed from the seed commit"
    return True, None


def plans(draw_result, template, base, machines=MACHINES):
    """{machine: plan}: the template's keys and values, plus the per-machine keys campaign.check_plan expects."""
    out = {}
    for m in machines:
        out[m] = dict(template, mode=draw_result["mode"], machine=m, base=base,
                      draw_sha256=hashlib.sha256(canon(draw_result)).hexdigest(), draw_groups=draw_result["groups"],
                      groups=draw_result["machines"][m], zero_noise_case=draw_result["zero_noise_case"])
    return out


def main(argv):
    if argv[:1] == ["draw"] and len(argv) == 5:
        r = draw(argv[1], argv[2], Path(argv[3]).read_bytes())
        Path(argv[4]).write_bytes(canon(r))
        print(json.dumps({g: v[:3] + ["..."] for g, v in r["groups"].items()}))
        return True
    if argv[:1] == ["plans"] and len(argv) in (5, 6):
        ms = argv[5].split(",") if len(argv) == 6 else MACHINES
        ps = plans(json.loads(Path(argv[1]).read_text()), json.loads(Path(argv[2]).read_text()), argv[3], ms)
        out = Path(argv[4])
        out.mkdir(parents=True, exist_ok=True)
        for m, p in ps.items():
            (out / f"PLAN_{m}.json").write_text(json.dumps(p, indent=1, sort_keys=True) + "\n")
        print(json.dumps({m: {g: v["seeds"] for g, v in p["groups"].items()} for m, p in ps.items()}))
        return True
    if argv[:1] == ["check"] and len(argv) == 5:
        ok, why = check(argv[1], argv[2], argv[3], argv[4])
        print(json.dumps(dict(ok=ok, why=why)))
        return ok
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
