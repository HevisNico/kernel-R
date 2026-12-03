"""mmcheck.py TEMP SEED [OUT.json]   Check: the mismatch-drawn model parameters of a few R-cell transistors are identical at 0, 27, 60 C
(same mismatch seed), and differ for another mismatch seed. Same session path as the calibration (setseed, reset)."""
import json, sys
from pathlib import Path
import os
REPO = Path(__file__).resolve().parents[1]
PDK = Path(os.environ.get("PT_PDK", REPO / "circuit" / "pdk")).resolve()
sys.path.insert(0, str(REPO / "layered-networks"))
import stage_d, spec as specmod
T, seed = int(sys.argv[1]), int(sys.argv[2])
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else None
s = specmod.load(str(REPO / "layered-networks/specs/xor3.json"))
cfg, _ = stage_d.config("config_inverter_c5.json"); cfg["circuit"]["pdk"] = str(PDK); cfg["circuit"]["temperature"] = T
import tempfile
BUILD = Path(os.environ.get("PT_BUILD", (OUT.resolve().parents[2] if OUT else Path.cwd()) / "build"))
BUILD.mkdir(parents=True, exist_ok=True)
net = stage_d.StageDNetwork(s, cfg, Path(tempfile.mkdtemp(prefix=f"mm_T{T}_s{seed}_", dir=BUILD)), seed)
net.ses.run(1.13e-6)
out = {}
for dev in ["m.xc1_0.x1.xmin.msky130_fd_pr__nfet_01v8", "m.xc2_0.x2.xmout.msky130_fd_pr__nfet_01v8",
            "m.xc1_0.x1.xnad.xmp1.msky130_fd_pr__pfet_01v8"]:
    out[dev] = {}
    for par in ["vth0", "u0", "toxe"]:
        txt = net.ses.cmd(f"showmod {dev} : {par}")
        out[dev][par] = " ".join(l.strip() for l in txt.splitlines() if par in l.lower() or "model" in l.lower())
    out[dev]["inst_vth(T)"] = net.ses.cmd(f"print @{dev}[vth]").strip()
net.ses.close()
res = json.dumps(dict(T=T, seed=seed, params=out), indent=1)
print(res)
if OUT:
    OUT.write_text(res + "\n")
