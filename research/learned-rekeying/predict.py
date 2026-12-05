"""Predictions, from each instance's campaign calibration only (stage D), written before any variant run.

  python3 -I predict.py OUT.json INSTANCE...

Per cell: gap = u[port 1] - u[port 2] (u = v(vmem) - v(sum)); a write on port p lowers u[p] by its dose D_p.
  final gap = gap0 - n1*D1 + n2*D2
gap0 = D/record.json scans.u0, D_p = scans.D, n_p = number of silent reads (s) of the calibration words on the units
that write port p (both: ports 1 and 2; either: group 0 -> port 1, group 1 -> port 2; copy: port 1). This linear model
reproduces the calibration's own end gap on all 492 cells of campaign v6 within 1.2 uV, sign always right.
Variants: ref, rev, rr, xnor keep every unit (order and wiring change, not which ports write); mask_or_g1 drops the
group-1 unit of c2_0; mask_out drops c3_0's unit.
Noisy runs: a sign is predicted only where |final gap| > NOISY_MARGIN (else: abstain).
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
NOISY_MARGIN_V = 0.5e-3   # twice the largest noisy-vs-noiseless deviation of a gap seen in campaign v6 (0.23 mV)
MASKS = {"mask_or_g1": {("c2_0", 1)}, "mask_out": {("c3_0", 0)}}   # (cell, group) units dropped
VARIANTS = ("ref", "rev", "rr", "xnor", "mask_or_g1", "mask_out")
# The extension's re-keying test (ext/REKEY_TEST.md) adds mask_or_g0 with `predict.py --p4 OUT.json INSTANCE...`; the
# default output, and so PREDICTIONS.json, is unchanged. P4_DOC is the model text PREDICTIONS_P4.json was written with.
MASKS["mask_or_g0"] = {("c2_0", 0)}
VARIANTS_P4 = ("ref", "rev", "rr", "xnor", "mask_or_g1", "mask_or_g0", "mask_out")
P4_DOC = __doc__.replace(
    "group-1 unit of c2_0; mask_out drops c3_0's unit.",
    "group-1 unit of c2_0; mask_or_g0 drops the group-0 unit of c2_0 (added later, for the re-keying test of\n"
    "ext/REKEY_TEST.md; it assumes that dropping a unit changes no other unit's word); mask_out drops c3_0's unit.")


ANALYSIS = ("origin/evidence/campaign-v6-analysis", "research/layered-networks/campaign-v6/analysis/RESULTS.json")


def ensure_ref(ref):
    """Fetch an evidence branch (depth 1) when this clone does not have it yet."""
    if subprocess.run(["git", "-C", str(REPO), "rev-parse", "-q", "--verify", ref], capture_output=True).returncode:
        branch = ref.removeprefix("origin/")
        subprocess.run(["git", "-C", str(REPO), "fetch", "-q", "--depth", "1", "origin",
                        f"{branch}:refs/remotes/{ref}"], check=True)


def machine_of(inst):
    return git_json(*ANALYSIS)["instances"][inst]["machine"]


def git_json(ref, path):
    ensure_ref(ref)
    return json.loads(subprocess.check_output(["git", "-C", str(REPO), "show", f"{ref}:{path}"]))


def calib(inst):
    k = machine_of(inst)
    base = f"research/layered-networks/campaign-v6/results/{k}/{inst}"
    ref = f"origin/evidence/campaign-v6-{k}"
    out = HERE / "calib" / inst
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for rel in ("D/record.json", "D/fit_d.json", "N0/noisy_record.json"):
        d = git_json(ref, f"{base}/{rel}")
        p = out / rel.replace("/", "_")
        p.write_text(json.dumps(d, indent=1) + "\n")
        files[rel] = dict(source=f"{ref}:{base}/{rel}", sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    return k, files, json.loads((out / "D_record.json").read_text()), json.loads((out / "D_fit_d.json").read_text()), \
        json.loads((out / "N0_noisy_record.json").read_text())


def predict(inst, variants=VARIANTS):
    k, files, D, fit, n0 = calib(inst)
    gates = {c["cell"]: c["gate"] for c in fit["cells"]}
    u0, dose = D["scans"]["u0"], D["scans"]["D"]
    units = {}
    for key, w in D["words"].items():
        layer, i, g = map(int, key.split("/"))
        units[(f"c{layer}_{i}", g)] = w
    out = dict(instance=inst, machine=k, files=files, gates=gates,
               u0_mV={c: [v * 1e3 for v in u] for c, u in u0.items()},
               dose_mV={c: v * 1e3 for c, v in dose.items()},
               campaign_N0_u0={c: u for c, u in n0["slots"][0]["u"].items()},
               calibration_words={f"{c}/{g}": w for (c, g), w in units.items()}, variants={})
    for v in variants:
        drop = MASKS.get(v, set())
        cells = {}
        for c, (a, b) in u0.items():
            n = {1: 0, 2: 0}
            words = {}
            for (cc, g), w in units.items():
                if cc != c or (cc, g) in drop:
                    continue
                words[str(g)] = w
                s = w.count("s")
                if gates[c] == "both":
                    n[1] += s
                    n[2] += s
                elif gates[c] == "either":
                    n[g + 1] += s
                elif gates[c] == "copy":
                    n[1] += s
                else:
                    raise ValueError(gates[c])
            gap = (a - b) - n[1] * dose.get(f"{c}/1", 0.0) + n[2] * dose.get(f"{c}/2", 0.0)
            cells[c] = dict(words=words, writes={"1": n[1], "2": n[2]}, final_gap_mV=gap * 1e3,
                            sign="+" if gap > 0 else "-",
                            noisy_sign=("+" if gap > 0 else "-") if abs(gap) > NOISY_MARGIN_V else "abstain")
        out["variants"][v] = cells
    ref = out["variants"]["ref"]
    for v in variants:
        for c, x in out["variants"][v].items():
            x["differs_from_ref"] = x["sign"] != ref[c]["sign"]
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    p4 = argv[0] == "--p4"
    if p4:
        argv = argv[1:]
    res = dict(what="predictions from campaign v6 calibration only, before any variant run",
               model=P4_DOC if p4 else __doc__, noisy_margin_mV=NOISY_MARGIN_V * 1e3,
               instances=[predict(i, VARIANTS_P4 if p4 else VARIANTS) for i in argv[1:]])
    Path(argv[0]).write_text(json.dumps(res, indent=1) + "\n")
    for p in res["instances"]:
        print(p["instance"], {v: "".join(x["sign"] for x in cells.values()) for v, cells in p["variants"].items()},
              {c: round(x["final_gap_mV"], 3) for c, x in p["variants"]["ref"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
