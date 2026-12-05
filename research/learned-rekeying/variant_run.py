"""One network run of campaign v6's stage N (controls4.stagen, unchanged), with a variant of the training calendar.

Exploratory, not preregistered in the repository's sense. The repository's code is imported, never edited:
the only change is noise2.train_and_test, replaced for this process by a variant built here.

  python3 -B variant_run.py VARIANT INSTANCE OUT [ROUND] [ns=FAKEPID]

VARIANT
  ref         the campaign's calendar (a replay of N0 when ROUND is 0)
  rev         in each layer, the training units in reverse order (groups reversed, cells reversed)
  rr          in each layer, the units interleaved round by round (one slot of each unit in turn)
  mask_or_g1  the `or` cell (layer 2) is never trained on its group 1: its port 2 is never written
  mask_or_g0  the `or` cell (layer 2) is never trained on its group 0: its port 1 is never written
  mask_out    the `out` cell (layer 3) is never trained
  xnor        the same deck (same cells, same mismatch draw), trained for x0 xnor x1 (specs/xnor3.json)
  adv_replay  the campaign's calendar, then an adversary with every write gate open replays the two training
              patterns (10, 01), alternated, 5 times each, before the tests
  adv_off_a   the same, with the two other patterns (00, 11), 10 times each, in a random order (seed 1)
  adv_off_b   the same as adv_off_a in another random order (seed 2)
INSTANCE   XOR3_<seed>
ROUND      0 = no noise (default); n > 0 = noise2/noise3 noise with noise seed 10*seed + n
ns=N       with ROUND > 0: the noise seed (FAKEPID) is N instead of 10*seed + ROUND (noise2.noise_seed replaced in
           this process); the record's noise_seed field carries N

A training unit is (layer, group, stimulus, cells), as noise2.train_and_test forms them with run.Net.partitions; a
unit's rounds stop as in the campaign (fired twice in a row, at most max_rounds). Tests are the campaign's.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "layered-networks"
sys.path.insert(0, str(REPO))
import controls4  # noqa: E402
import noise2  # noqa: E402
import spec as specmod  # noqa: E402

OVERLAY = "config_inverter_c5.json"
VARIANTS = ("ref", "rev", "rr", "mask_or_g1", "mask_or_g0", "mask_out", "xnor", "adv_replay", "adv_off_a", "adv_off_b")
# The adversary's traffic, after the campaign's training and before the tests: every cell's write gate open, every
# layer routed, one input pattern per slot.
ADVERSARY = {"adv_replay": dict(patterns=((1, 0), (0, 1)), rounds=5, seed=None),     # the training patterns, alternated
             "adv_off_a": dict(patterns=((0, 0), (1, 1)), rounds=10, seed=1),         # the other two, random order
             "adv_off_b": dict(patterns=((0, 0), (1, 1)), rounds=10, seed=2)}         # the same, another order


def adversary_sequence(variant):
    import random
    a = ADVERSARY[variant]
    seq = [p for _ in range(a["rounds"]) for p in a["patterns"]]
    if a["seed"] is not None:
        random.Random(a["seed"]).shuffle(seq)
    return seq


def one_round(net, s, k, unit, state, lessons, words, calc, log):
    """One lesson slot for every unfinished cell of UNIT: noise2.train_and_test's loop body, unchanged."""
    g, stim, _ = unit
    x = specmod.line_pattern(s, stim)
    cells = set(state)
    r_ = net.slot("lesson", x, k, {k: cells}, {f"c{k}_{i}" for i in cells},
                  dict(layer=k, group=g, cells=sorted(cells), stimulus=sorted(stim)))
    idx = len(net.slots) - 1
    for i in sorted(cells):
        r = next(r for r in r_["reads"] if r["layer"] == k and r["index"] == i)
        f = r["emission"] is not None
        st = state[i]
        lessons.append(dict(layer=k, cell=i, group=g, round=st["r"], slot=idx))
        st["word"] += "F" if f else "s"
        st["run"] = st["run"] + 1 if f else 0
        st["r"] += 1
        if st["run"] >= calc["hold"] or st["r"] >= calc["max_rounds"]:
            words[(k, i, g)] = st["word"]
            log(f"lesson layer {k} cell {i} group {g}: {st['word']}")
            del state[i]


def make_train(variant):
    def train_and_test(net, s, cfg, log):
        calc = cfg["calendar"]
        lessons, words, tests = [], {}, []
        for l in range(len(s["layers"])):
            k = l + 1
            units = [(g, stim, members) for g in range(2) for stim, members in net.partitions(l, g)]
            if variant == "mask_or_g1":
                units = [u for u in units if not (k == 2 and u[0] == 1)]
            if variant == "mask_or_g0":
                units = [u for u in units if not (k == 2 and u[0] == 0)]
            if variant == "mask_out":
                units = [u for u in units if k != 3]
            if variant == "rev":
                units = units[::-1]
            states = [{i: dict(r=0, run=0, word="") for i in members} for (_, _, members) in units]
            log(f"layer {k} units: {[(g, sorted(stim), m) for g, stim, m in units]} ({variant})")
            if variant == "rr":
                while any(states):
                    for u, st_ in zip(units, states):
                        if st_:
                            one_round(net, s, k, u, st_, lessons, words, calc, log)
            else:
                for u, st_ in zip(units, states):
                    while st_:
                        one_round(net, s, k, u, st_, lessons, words, calc, log)
        if variant in ADVERSARY:
            every = {f"c{k}_{i}" for k, nodes in enumerate(s["layers"], 1) for i in range(len(nodes))}  # spec.load: lists
            for n, pat in enumerate(adversary_sequence(variant)):
                net.slot("adversary", specmod.rails(s, tuple(bool(b) for b in pat)), len(s["layers"]), {}, every,
                         dict(pattern=list(pat), adversary=variant, order=n))
                log(f"adversary {variant} slot {n}: pattern {''.join(map(str, pat))}")
        for x in specmod.patterns(s["m"]):
            r_ = net.slot("test", specmod.rails(s, x), len(s["layers"]), {}, set(), dict(pattern=[int(b) for b in x]))
            tests.append(len(net.slots) - 1)
            top = r_["reads"][-1]
            log(f"test {''.join(str(int(b)) for b in x)}: out {'FIRE' if top['emission'] is not None else 'silent'}")
        return lessons, words, tests
    return train_and_test


def main(argv):
    kw = dict(a.split("=", 1) for a in argv if "=" in a)
    argv = [a for a in argv if "=" not in a]
    if len(argv) not in (3, 4) or argv[0] not in VARIANTS or set(kw) - {"ns"}:
        print(__doc__)
        return 2
    variant, inst, out = argv[0], argv[1], Path(argv[2])
    rnd = int(argv[3]) if len(argv) == 4 else 0
    if "ns" in kw:
        assert rnd > 0, "ns= needs ROUND > 0"
        ns = int(kw["ns"])
        noise2.noise_seed = lambda s, r: ns
    tag, seed = inst.split("_")
    assert tag == "XOR3", "the variants are written for the XOR3 topology"
    spec = HERE / "specs" / "xnor3.json" if variant == "xnor" else REPO / "specs" / "xor3.json"
    noise2.train_and_test = make_train(variant)
    out.mkdir(parents=True, exist_ok=True)
    rec = controls4.stagen(str(spec), out, int(seed), rnd, overlay=OVERLAY,
                           extra=dict(experiment=dict(variant=variant, instance=inst, round=rnd, ns=kw.get("ns"),
                                                     spec=str(spec.relative_to(HERE.parents[1])))))
    print(json.dumps(dict(status=rec["status"], words=rec["words"], cost=rec["cost"])))
    return 0 if rec["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
