"""Scratch measurement (published with the rehearsal evidence): the tau_min sweep. Seed 75839's sealed plan with the writes of ports
c2_0/2 (an either cell) and c3_0/1 (a copy cell) commanded at fraction K (plan re-hashed); replayed by arms.py stagen
(selftrim) with the injected noise at noise seed NS (noise2.noise_seed patched). TRIM_VERIFY.json is written right
after the trim slots, before the network run, which the caller stops once it exists.
  calib_ns.py-like usage: tau_sweep.py NS K OUTDIR
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import os
import json, sys
from fractions import Fraction
from pathlib import Path
CODE = Path(os.environ["REPO"] + "/research/campaign-v7")
NZ = Path(os.environ["NOISE_TREE"] + "")
sys.path[:0] = [str(CODE), str(NZ / "research/layered-networks")]
import noise2
ns, k, out = int(sys.argv[1]), float(Fraction(sys.argv[2])), Path(sys.argv[3])
noise2.noise_seed = lambda seed, rnd: ns
import controller as C
p = json.loads(Path(os.environ["OUTROOT"] + "/XOR3_75839/calib/PLAN.json").read_text())
for w in p["writes"]:
    if w["ports"] in (["c2_0/2"], ["c3_0/1"]):
        g = p["groups"][w["group"]]
        w["k"] = k
        w["ds"] = g["A"] * k + g["B"]          # the commanded dose in steps, dose(k) = A k + B
p.pop("sha256")
p["sha256"] = C.sha_obj(p)
out.mkdir(parents=True, exist_ok=True)
(out / "PLAN.json").write_text(json.dumps(p, indent=1))
import arms
arms.cmd_stagen("selftrim", str(out / "PLAN.json"), str(NZ), os.environ["REPO"] + "/research/layered-networks/specs/xor3.json",
                str(out / "N"), "75839", "1", "seal_log=a0beee948a8780172d0c7b9d87c8e79c7791bfcb",
                "seal_branch=evidence/campaign-v7-rehearsal-records-K01", "overlay=config_inverter_c5.json")
