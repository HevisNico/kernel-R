"""Adversary test 2: dry run of variant_run.make_train with a fake network (no SPICE). Development only.

  python3 -B adv_dry.py

For ref and the three adversaries, the training calendar is run against a fake network whose cells fire from their
third read on. Each slot's arguments are checked: line patterns as booleans of the deck's width, adversary slots with
every layer routed and every cell's write gate open. Prints the slots per kind and the adversary's pattern order.
Written after the first pilot attempt stopped on a code error once training had ended (ADV_PLAN.md, Pilot log).
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import variant_run as vr                      # noqa: E402  (puts layered-networks on sys.path)
import noise3, run, spec as specmod           # noqa: E402

s = specmod.load(str(vr.REPO / "specs" / "xor3.json"))
cfg = noise3._cfg(vr.OVERLAY)


class Fake:
    def __init__(self):
        self.s, self.cfg, self.slots, self.calls = s, cfg, [], []
        self.cells = {f"c{k}_{i}" for k, nodes in enumerate(s["layers"], 1) for i in range(len(nodes))}
        self.n = {}

    partitions = run.Network.partitions

    def slot(self, kind, lines, top, allowed, ungated, info):
        assert set(ungated) <= self.cells, ungated
        assert len(lines) == s["lines"] and all(isinstance(b, bool) for b in lines), lines
        self.calls.append((kind, tuple(lines), top, dict(allowed), sorted(ungated), info))
        reads = []
        for k in range(1, top + 1):
            for i in range(len(s["layers"][k - 1])):
                if allowed.get(k) is None or i in allowed[k]:
                    key = (k, i, kind)
                    self.n[key] = self.n.get(key, 0) + 1
                    reads.append(dict(layer=k, index=i, emission=1.0 if self.n[key] > 2 else None))
        self.slots.append(dict(kind=kind))
        return dict(reads=reads)


for v in ("ref", "adv_replay", "adv_off_a", "adv_off_b"):
    net = Fake()
    lessons, words, tests = vr.make_train(v)(net, s, cfg, lambda m: None)
    adv = [c for c in net.calls if c[0] == "adversary"]
    print(v, "lessons", len(lessons), "words", len(words), "tests", len(tests), "adversary slots", len(adv))
    for c in adv[:3]:
        print("   ", c[1], "top", c[2], "allowed", c[3], "ungated", c[4], c[5])
    if adv:
        print("    patterns in order:", " ".join("".join(map(str, c[5]["pattern"])) for c in adv))
        assert all(c[4] == sorted(net.cells) for c in adv) and all(c[3] == {} and c[2] == 3 for c in adv)
    print("    tests lines:", [c[1] for c in net.calls if c[0] == "test"])
