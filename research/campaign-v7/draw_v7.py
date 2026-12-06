"""Campaign v7: the seed draw from a drand quicknet beacon, and the split over the machines.

  draw_v7.py round   PUSH_TIME_ISO                          the round the announce rule fixes (D-10: 600 s)
  draw_v7.py draw    MODE ROUND.json PUSH_TIME EXCLUDED.json OUT.json
  draw_v7.py check   MODE ROUND.json PUSH_TIME EXCLUDED.json DRAW.json    recompute, refuse if it differs (exit 1)

The beacon (research/layered-networks beacon_chain.py and beacon_verify.py, imported unchanged): the chain is drand
quicknet, pinned by its chain hash (beacon_chain.check); ROUND is the first quicknet round whose time is at least
ANNOUNCE_DELAY_S = 600 s after the push time of the announce commit (beacon_verify.round_after); the round's BLS
signature and its randomness = sha256(signature) are verified (beacon_verify.verify, py_ecc pinned in
requirements_beacon.txt) before anything is drawn.

The rule (draft E.2): for k = 0, 1, 2, ...: H = SHA-256(randomness + "|" + round + "|" + label + "|" + k), read as a
big-endian integer, label "NET7" for the campaign; candidate S = 10 000 + (H mod 90 000) (draw_seeds.draw's formula
with the randomness in place of the beacon). A candidate
is kept if it is not in the exclusion list, not already kept, and none of 10 S + j, j = 0..4 (D-7), is in the list.
The first N kept seeds are the pairs' seeds, in draw order (N = 60 for the campaign; for the rehearsal, if P-12 chooses
drand, its size and label from PLACEHOLDERS.json). The split: dealt in draw order to the machines one at a time in
turn (their number is P-19, n_machines_P19 in PLACEHOLDERS.json, the one source).
"""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
sys.path.insert(0, str(LN))
import beacon_chain  # noqa: E402
import beacon_verify  # noqa: E402

LO, SPAN = 10000, 90000
GROUP = "XOR3"
NOISE_J = range(5)
ANNOUNCE_DELAY_S = 600                                      # D-10
CAMPAIGN_SIZE = 60                                          # E.2, N = 60
DRAWS = HERE / "draws"                                      # where a draw is published: in the tree, on main


def draw_path(mode):
    """The published draw of MODE: research/campaign-v7/draws/DRAW_<MODE>.json, committed (after the announce commit,
    E.2) where the analysis's fresh clone reads it (E.4)."""
    return DRAWS / f"DRAW_{mode.upper()}.json"


DRAND_SOURCE = "drand quicknet"                              # the campaign's only source (and P-12's first)
COMMIT_SOURCE = "freeze commit (v6 rule)"                    # P-12's second source: the rehearsal only


def sizes_labels():
    """{mode: (size, label)}: the campaign's (N = 60, the label P-38) and the rehearsal's (P-12: size and label), read
    from PLACEHOLDERS.json; a null is refused by draw()."""
    import placeholders
    r = placeholders.get("rehearsal_P12") or {}
    return dict(campaign=(CAMPAIGN_SIZE, placeholders.get("draw_label_P38")), rehearsal=(r.get("size"), r.get("label")))


def draw_from_commit(mode, commit, excluded_bytes, n_machines=None):
    """P-12's second source for the rehearsal: the seeds from the freeze commit's 40-hex hash by v6's rule (draw_v6:
    candidate S from SHA-256(commit | label | group | k), reused), with v7's exclusion test (10 S + 0..4)."""
    import draw_v6
    n, label = sizes_labels()[mode]
    if not isinstance(n, int) or n < 1 or not label:
        raise SystemExit(f"refused: the {mode} size or label is not set (a placeholder)")
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        raise SystemExit(f"refused: {commit!r} is not a full 40-hex commit hash")
    ex = load_excluded(excluded_bytes)
    out, k = [], 0
    while len(out) < n:
        s = draw_v6.candidate(commit, label, GROUP, k)
        k += 1
        if s in out or excluded_test(s, ex):
            continue
        out.append(s)
    if n_machines is None:
        n_machines = n_machines_placeholder()
    return dict(format=FORMAT, mode=mode, label=label, group=GROUP, spec=SPEC, size=n, source=COMMIT_SOURCE,
                seed_commit=commit, seeds=out, candidates_tried=k, machines=split(out, n_machines), d4_audit=d4_audit(out),
                excluded_sha256=hashlib.sha256(excluded_bytes).hexdigest(), excluded_count=len(ex),
                noise_seeds="10 S + 1..3 (N1-N3), 10 S + 4 (calibration)")


def n_machines_placeholder():
    import placeholders
    return placeholders.get("n_machines_P19")                 # P-19, the one source of the number of machines
SPEC = "specs/xor3.json"
FORMAT = "campaign-v7-draw/1"
EXCLUDED_FORMAT = "campaign-v7-excluded/1"


def canon(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


def candidate(randomness, rnd, label, k):
    h = int.from_bytes(hashlib.sha256(f"{randomness}|{rnd}|{label}|{k}".encode()).digest(), "big")
    return LO + h % SPAN


def excluded_test(s, ex):
    return s in ex or any(10 * s + j in ex for j in NOISE_J)


def load_excluded(b):
    x = json.loads(b)
    if x.get("format") != EXCLUDED_FORMAT or not isinstance(x.get("seeds"), list):
        raise SystemExit(f"refused: the exclusion list is not {EXCLUDED_FORMAT}")
    seeds = x["seeds"]
    if any(not isinstance(s, int) or isinstance(s, bool) or s < 0 for s in seeds) or seeds != sorted(set(seeds)):
        raise SystemExit("refused: the exclusion list's seeds are not sorted distinct non-negative integers")
    return set(seeds)


def draw_core(randomness, rnd, label, ex, n):
    out, k = [], 0
    while len(out) < n:
        s = candidate(randomness, rnd, label, k)
        k += 1
        if s in out or excluded_test(s, ex):
            continue
        out.append(s)
    return out, k


D4_EVERY = 6                                                # C.7, v6 A.9: the 6th, 12th, ... seed in draw order


def d4_audit(seeds):
    """The D4 audit's seeds: the 6th, 12th, ... of SEEDS in draw order (v6 draw_v6.d4_audit's rule, one group)."""
    return [s for i, s in enumerate(seeds, 1) if i % D4_EVERY == 0]


def split(seeds, n_machines):
    if not isinstance(n_machines, int) or n_machines < 1:
        raise SystemExit("refused: the number of machines is not set (P-19, n_machines_P19 in PLACEHOLDERS.json)")
    names = [f"K{i:02d}" for i in range(1, n_machines + 1)]
    out = {m: [] for m in names}
    for i, s in enumerate(seeds):
        out[names[i % n_machines]].append(s)
    return out


def checked_round(rnd_doc, push_time, verify=beacon_verify.verify):
    """The round's number and randomness, after every beacon check; raises SystemExit otherwise."""
    if not beacon_chain.check():
        raise SystemExit("refused: the pinned quicknet chain does not give its chain hash")
    chain = beacon_chain.QUICKNET
    want = beacon_verify.round_after(chain, push_time, ANNOUNCE_DELAY_S)
    if int(rnd_doc.get("round", -1)) != want:
        raise SystemExit(f"refused: the round is {rnd_doc.get('round')}, the announce rule gives {want}")
    r = verify(chain, rnd_doc)
    if not r.get("ok"):
        raise SystemExit(f"refused: the beacon round does not verify: {r}")
    rand = rnd_doc["randomness"]
    if not re.fullmatch(r"[0-9a-f]{64}", rand):
        raise SystemExit("refused: the randomness is not 64 lowercase hex characters")
    return want, rand


def draw(mode, rnd_doc, push_time, excluded_bytes, n_machines=None, verify=beacon_verify.verify):
    """N_MACHINES: None reads P-19 from PLACEHOLDERS.json (the one source; tests pass a number)."""
    sl = sizes_labels()
    if mode not in sl:
        raise SystemExit(f"refused: mode {mode!r}")
    n, label = sl[mode]
    if not isinstance(n, int) or n < 1 or not label:
        raise SystemExit(f"refused: the {mode} size or label is not set (a placeholder: P-12 for the rehearsal)")
    if n_machines is None:
        n_machines = n_machines_placeholder()
    rnd, rand = checked_round(rnd_doc, push_time, verify)
    ex = load_excluded(excluded_bytes)
    seeds, tried = draw_core(rand, rnd, label, ex, n)
    if len(set(seeds)) != len(seeds) or any(excluded_test(s, ex) for s in seeds):
        raise SystemExit("refused: the drawn seeds are not distinct, or one of them or of their noise seeds is excluded")
    return dict(format=FORMAT, mode=mode, label=label, group=GROUP, spec=SPEC, size=n,
                beacon=dict(chain_hash=beacon_chain.CHAIN_HASH, round=rnd, randomness=rand,
                            signature=rnd_doc["signature"], announce_push_time=push_time,
                            announce_delay_s=ANNOUNCE_DELAY_S),
                seeds=seeds, candidates_tried=tried, machines=split(seeds, n_machines), d4_audit=d4_audit(seeds),
                excluded_sha256=hashlib.sha256(excluded_bytes).hexdigest(), excluded_count=len(ex),
                noise_seeds="10 S + 1..3 (N1-N3), 10 S + 4 (calibration)")


def main(argv):
    if argv[:1] == ["round"] and len(argv) == 2:
        r = beacon_verify.round_after(beacon_chain.QUICKNET, argv[1], ANNOUNCE_DELAY_S)
        print(json.dumps(dict(round=r, round_time_unix=beacon_verify.round_time(beacon_chain.QUICKNET, r))))
        return 0
    if argv[:1] in (["draw"], ["check"]) and len(argv) == 6:
        res = draw(argv[1], json.loads(Path(argv[2]).read_text()), argv[3], Path(argv[4]).read_bytes())
        if argv[0] == "draw":
            Path(argv[5]).write_bytes(canon(res))
            print(json.dumps(dict(seeds=res["seeds"][:5] + ["..."], tried=res["candidates_tried"])))
            return 0
        ok = Path(argv[5]).read_bytes() == canon(res)
        print(json.dumps(dict(ok=ok)))
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
