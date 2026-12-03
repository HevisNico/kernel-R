"""Campaign v7: the exclusion list, built by hand from the seeds known to be used, each with its noise seeds
10 S + j, j = 0..4 (D-7: rounds 1-3 and the calibration's 10 S + 4; 10 S + 0 kept as v6 does). There is no scan.

  python -B excluded_v7.py build MODE OUT.json      MODE: final (every source filled) or test (placeholders allowed)
  python -B excluded_v7.py check FILE.json          the coverage check alone, on an existing list

The sources (draft Appendix E.5), each read from this tree (main) or fixed below:
- v6, whole: campaign-v6/EXCLUDED_CAMPAIGN.json (16 519 numbers: the register EXCLUDED.json and every earlier source);
- v6, drawn: every seed of campaign-v6/DRAW_CAMPAIGN.json (168) and campaign-v6/DRAW_REHEARSAL2.json (44);
- TUNING, every instance used to shape or test the self-trim rule: the margin-trim-sim pilot XOR3_42193; the 19
  margin-trim-sim step-2 instances; XOR3_32449, ANDOR3_99597, XOR3_36892, XOR3_34461; the timing-family test
  instances XOR3_60616, XOR3_29811, XOR3_33202; with the noise seeds the self-trim study used (421934..421938);
- FEASIBILITY: any further feasibility instance (PLACEHOLDER P-22, empty until given);
- LAYERS_5_7: the five- and seven-layer design seeds 56047, 84439, 91132;
- V7_DEV: every v7 rehearsal and development seed, under any freeze (filled before the announce commit);
- CRYPTO: the crypto/PUF campaign's instances (PLACEHOLDER P-34 until given).
Every source seed is added with 10 S + 0..4; the explicit noise seeds are added as they are. The check: the file is
draw_v7's format, its seeds are sorted distinct non-negative integers, and they are exactly the union above.
"""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LN = HERE.parent / "layered-networks"
V6 = LN / "campaign-v6"
sys.path.insert(0, str(HERE))
import draw_v7  # noqa: E402

NOISE_J = range(5)                                          # 10 S + 0..4
V6_LIST = V6 / "EXCLUDED_CAMPAIGN.json"
V6_DRAWS = (V6 / "DRAW_CAMPAIGN.json", V6 / "DRAW_REHEARSAL2.json")
TUNING = dict(pilot=(42193,),
              margin_trim_step2=(12488, 32449, 39913, 41747, 45523, 80993, 99308,                    # XOR3
                                 24064, 30894, 42002, 43479, 50458, 66884, 67258, 71509, 73070, 89486, 99597,  # ANDOR3
                                 76342),                                                             # NOT1
              self_trim=(32449, 99597, 36892, 34461),
              timing_family=(60616, 29811, 33202),
              noise_seeds=(421934, 421935, 421936, 421937, 421938))
FEASIBILITY = ()                                            # PLACEHOLDER P-22: further feasibility instances
LAYERS_5_7 = (56047, 84439, 91132)
V7_DEV = ()                                                 # every v7 rehearsal and development seed, when known
CRYPTO = None                                               # PLACEHOLDER P-34: a tuple of seeds, to be given
PLACEHOLDERS = ("CRYPTO",)


def with_noise(seeds):
    return {x for s in seeds for x in (s, *(10 * s + j for j in NOISE_J))}


def sources(final=True):
    missing = [n for n in PLACEHOLDERS if globals()[n] is None]
    if final and missing:
        raise SystemExit(f"refused: the sources {missing} are not given yet (build test for a draft list)")
    v6 = json.loads(V6_LIST.read_text())
    drawn = sorted({s for f in V6_DRAWS for v in json.loads(f.read_text())["groups"].values() for s in v})
    tuning = sorted({s for k, v in TUNING.items() if k != "noise_seeds" for s in v})
    out = dict(v6_list=dict(path=str(V6_LIST.relative_to(HERE.parent.parent)), sha256=hashlib.sha256(V6_LIST.read_bytes()).hexdigest(),
                            count=len(v6["seeds"])),
               v6_drawn=drawn, tuning={k: list(v) for k, v in TUNING.items()}, feasibility=list(FEASIBILITY),
               layers_5_7=list(LAYERS_5_7), v7_dev=list(V7_DEV), crypto=None if CRYPTO is None else sorted(CRYPTO),
               missing=missing)
    seeds = set(v6["seeds"]) | with_noise(drawn) | with_noise(tuning) | set(TUNING["noise_seeds"]) | \
        with_noise(FEASIBILITY) | with_noise(LAYERS_5_7) | with_noise(V7_DEV) | with_noise(CRYPTO or ())
    return seeds, out


def build(final=True):
    seeds, src = sources(final)
    return dict(format=draw_v7.EXCLUDED_FORMAT, final=final, noise_j=list(NOISE_J), sources=src, count=len(seeds),
                seeds=sorted(seeds))


def check(b):
    x = json.loads(b)
    ex = draw_v7.load_excluded(b)
    want, _ = sources(final=bool(x.get("final")))
    if ex != want:
        return False, f"{len(ex - want)} integers not from the sources, {len(want - ex)} missing"
    return True, None


def main(argv):
    if argv[:1] == ["build"] and len(argv) == 3 and argv[1] in ("final", "test"):
        doc = build(argv[1] == "final")
        Path(argv[2]).write_bytes(draw_v7.canon(doc))
        ok, why = check(Path(argv[2]).read_bytes())
        print(json.dumps(dict(count=doc["count"], missing=doc["sources"]["missing"], ok=ok, why=why)))
        return 0 if ok else 1
    if argv[:1] == ["check"] and len(argv) == 2:
        ok, why = check(Path(argv[1]).read_bytes())
        print(json.dumps(dict(ok=ok, why=why)))
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
