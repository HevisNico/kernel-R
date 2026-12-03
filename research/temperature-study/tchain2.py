"""The temperature study's chain for a network with no front inverter (AMENDMENT_4.md). Development only.

  tchain2.py chain CFG.json OUT TEMP

It is tchain.py's `chain` with one difference: the inverter-gate file is passed to stage D and to stage_d7 augment
only when the spec has a front inverter. tchain.py (frozen at the plan commit, imported here unchanged) always passes
inverters=OUT/inv/inverter_gate.json, but it skips the inverter step when the spec has no front, so for ANDOR3 the
file never exists and stage_d7 augment stops with FileNotFoundError. campaign v6 ran ANDOR3 with no inverters=
argument (as control 1's sealcheck does), and this file does the same. Every other step, argument, record and check
is tchain.py's own: `step`, `load_cfg`, `check_decks` and the chain's order, outputs and stop rules.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tchain as T  # noqa: E402  (frozen at the plan commit; imported unchanged)


def has_front(c):
    spec = Path(c["freeze"]) / "research/layered-networks/specs" / Path(c["spec"]).name
    return bool(json.loads(spec.read_text())["front"])


def cmd_chain(cfgp, out, temp):
    c, out = T.load_cfg(cfgp), Path(out).resolve()
    L = c["freeze"] / "research" / "layered-networks"
    sp, seed, sd = L / c["spec"], c["seed"], L / "stage_d6.py"
    ov = "config_inverter_c5.json"
    kit = c["kit"] / "research" / "circuit" / "inverter" / "instances"
    budget = c["noise"] / "research" / "layered-networks" / "noise4_budget.json"
    front = has_front(c)
    inv = [f"inverters={out / 'inv' / 'inverter_gate.json'}"] if front else []      # the one difference
    chain = [
        ("deck", [T.PY, "-B", sd, "deck", sp, out / "deck.spice", f"overlay={ov}"], ["deck.spice"]),
        ("inverters", [T.PY, "-B", L / "indeck_noise4.py", kit, budget, out / "inv", "--deck", out / "deck.spice",
                       "--seed", seed], ["inv/inverter_gate.json", "inv/SHA256SUMS", "inv/K3_BUDGET.json"]),
        ("D", [T.PY, "-B", sd, "run", sp, out / "D", seed, f"overlay={ov}", "rule=one-port", *inv],
         ["D/record.json", "D/prediction.json"]),
        ("v5", [T.PY, "-B", L / "stage_d7.py", "augment", sp, out / "D", out / "V5", *inv], ["V5/prediction.json"]),
        ("seal", [T.PY, "-B", sd, "seal", out / "seal", out / "V5"], ["seal/SHA256SUMS", "seal/MANIFEST.json"]),
    ]
    for name, argv, outs in chain:
        if name == "inverters" and not front:
            continue
        if not T.step(c, out, name, argv, L, name, outs, temp):
            print(json.dumps(dict(chain="stopped", at=name)))
            break
        if name == "inverters" and not json.loads((out / "inv" / "K3_BUDGET.json").read_text()).get("ok"):
            print(json.dumps(dict(chain="stopped", at=name, why="inv/K3_BUDGET.json not ok (fail closed, as v6)")))
            break
    print(json.dumps(T.check_decks(out, temp)))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    if cmd == "chain":
        cmd_chain(*a)
    else:
        print(__doc__)
