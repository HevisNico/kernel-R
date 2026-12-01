"""Campaign v6: the rehearsal-2 exclusion list (campaign-v6/PREDICTION.md §1 and A.7), built by hand from the seeds
known to be used, each with its noise seeds 10 S + 0..3. There is no scan.

  python -B excluded_v6.py build OUT.json      writes the list (draw_v6.EXCLUDED_FORMAT, draw_v6.canon) and checks it
  python -B excluded_v6.py check FILE.json     the coverage check alone, on an existing list

The sources, each read from a fixed commit or from this tree:
- the register: research/layered-networks/EXCLUDED.json of this tree (the layered campaign's list on main), taken
  whole;
- rehearsal 1: the 18 drawn seeds of DRAW.json at f74b75fb (evidence/combined-rehearsal-draw-result);
- the yield lot: the 56 seeds of yield_lot.SEEDS (stage D only);
- the XOR study: step 1 ran on rehearsal-1 seeds (27735, 88529); step 2 (and step 2b, on the same seeds) and step 3
  drew their own seeds, read from dev/xor_step2/DRAW_STEP2.json and dev/xor_step3/DRAW_STEP3.json at b68fcccc
  (research/campaign-v5-dev), with the noise seeds those files list;
- the 21 development seeds of campaign v6, simulated before the freeze (campaign-v6/TEST_RUNS_V6.md, section 5).
Every source seed is added with 10 S + 0..3. The check: the file is the format draw_v6 reads, its seeds are sorted
distinct non-negative integers, and they are exactly the register plus every source seed and noise seed.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOP = HERE.parent.parent
sys.path.insert(0, str(HERE))
import draw_v6  # noqa: E402
import yield_lot  # noqa: E402

REGISTER = HERE / "EXCLUDED.json"
TEST_RUNS = HERE / "campaign-v6" / "TEST_RUNS_V6.md"
REHEARSAL1 = ("f74b75fbdf72a5e57abe4ef8c5694197df0335dd", "DRAW.json")
XOR_COMMIT = "b68fccccae6f4f18f525096e65beb3a3cf9986c5"
XOR_DRAWS = dict(xor_step2="research/layered-networks/dev/xor_step2/DRAW_STEP2.json",
                 xor_step3="research/layered-networks/dev/xor_step3/DRAW_STEP3.json")
DEVELOPMENT = (27574, 31575, 41367, 49255, 61584, 63844, 66881, 82286,       # first pass
               58568, 34206, 69547, 85889,                                     # K07
               29423, 40567, 42546, 45690, 50478, 63494, 64786, 85055, 94813)  # final pass


def show(commit, path):
    r = subprocess.run(["git", "-C", str(TOP), "show", f"{commit}:{path}"], capture_output=True)
    if r.returncode:
        raise SystemExit(f"refused: {commit[:12]}:{path} cannot be read (fetch it first): {r.stderr.decode().strip()}")
    return r.stdout


def with_noise(seeds):
    return {s for x in seeds for s in (x, *(10 * x + j for j in range(4)))}


def development_from_text():
    """The integers of TEST_RUNS_V6.md section 5, which must be DEVELOPMENT."""
    t = TEST_RUNS.read_text()
    sec = t.split("\n## 5. ", 1)[1].split("\n## ", 1)[0]
    return sorted(int(x) for x in re.findall(r"\b\d{5}\b", sec.split("first pass:", 1)[1]))


def sources():
    """{name: dict(seeds, numbers, from)}: each source's seeds and the numbers it adds (the seeds with their noise)."""
    out = {}
    r1 = json.loads(show(*REHEARSAL1))["groups"]
    s = sorted(x for v in r1.values() for x in v)
    out["rehearsal1"] = dict(seeds=s, numbers=sorted(with_noise(s)), source=f"{REHEARSAL1[0]}:{REHEARSAL1[1]}")
    s = sorted(x for v in yield_lot.SEEDS.values() for x in v)
    out["yield_lot"] = dict(seeds=s, numbers=sorted(with_noise(s)), source="yield_lot.py SEEDS")
    for name, path in XOR_DRAWS.items():
        rows = json.loads(show(XOR_COMMIT, path))["seeds"]
        s = sorted(x["seed"] for x in rows)
        listed = {n for x in rows for n in x["noise_seeds"]}
        out[name] = dict(seeds=s, numbers=sorted(with_noise(s) | listed), source=f"{XOR_COMMIT}:{path}")
    if development_from_text() != sorted(DEVELOPMENT):
        raise SystemExit("refused: the development seeds differ from TEST_RUNS_V6.md section 5")
    s = sorted(DEVELOPMENT)
    out["development_v6"] = dict(seeds=s, numbers=sorted(with_noise(s)),
                                 source="campaign-v6/TEST_RUNS_V6.md section 5")
    return out


def register():
    b = REGISTER.read_bytes()
    return set(json.loads(b)["seeds"]), hashlib.sha256(b).hexdigest()


def build():
    reg, reg_sha = register()
    src = sources()
    seeds = sorted(reg.union(*(set(v["numbers"]) for v in src.values())))
    return dict(format=draw_v6.EXCLUDED_FORMAT, seeds=seeds,
                sources=dict(register=dict(file="research/layered-networks/EXCLUDED.json", sha256=reg_sha,
                                           numbers=len(reg)),
                             **{k: dict(source=v["source"], seeds=v["seeds"], numbers=len(v["numbers"]),
                                        new=len(set(v["numbers"]) - reg)) for k, v in src.items()}),
                count=len(seeds))


def check(b):
    """The coverage check on the list's bytes. Returns a dict with ok and the reasons it is not."""
    why = []
    try:
        got = draw_v6.load_excluded(b)
    except SystemExit as e:
        return dict(ok=False, why=[str(e)])
    reg, _ = register()
    src = sources()
    for k, v in src.items():
        miss = sorted(set(v["numbers"]) - got)
        if miss:
            why.append(f"{k}: {len(miss)} numbers missing, e.g. {miss[:5]}")
    if reg - got:
        why.append(f"register: {len(reg - got)} numbers missing")
    want = reg.union(*(set(v["numbers"]) for v in src.values()))
    if got - want:
        why.append(f"{len(got - want)} numbers from no source, e.g. {sorted(got - want)[:5]}")
    x = json.loads(b)
    if x.get("count") != len(got):
        why.append("count differs from the number of seeds")
    if b != draw_v6.canon(x):
        why.append("not in draw_v6.canon form")
    return dict(ok=not why, why=why, count=len(got), sha256=hashlib.sha256(b).hexdigest())


def main(argv):
    if argv[:1] == ["build"] and len(argv) == 2:
        b = draw_v6.canon(build())
        Path(argv[1]).write_bytes(b)
        res = check(b)
    elif argv[:1] == ["check"] and len(argv) == 2:
        res = check(Path(argv[1]).read_bytes())
    else:
        sys.exit(__doc__)
    print(json.dumps(res, indent=1))
    return res["ok"]


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
