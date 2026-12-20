"""P-36 harness (to be published with the records): the nominal (zero-mismatch) stage D of the v6 XOR3 deck.

It runs the frozen v7 code's stage D (arms.py stage_d, the sham arm: every trim write gate closed, so the network is
untrimmed) unchanged, except that the deck's model section is the PDK's nominal corner "tt" instead of the Monte Carlo
mismatch section "tt_mm" (layered-networks/config.json circuit.section; deck.py writes it into the .lib line). Everything
else (spec, overlay, rule, eta_K3 = 0, the inverter gate) is as in the rehearsal's stage D of seed 75839.

  nominal_stage_d.py OUT
The pinned lean_cell table (P-36) is OUT/prediction.json (a sealed prediction with "cells").
Requires LAYERED_KERNEL_BUILD (the rehearsal's kernel build, P-39).
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import os
import sys
from pathlib import Path
CODE = Path(os.environ["REPO"] + "/research/campaign-v7")
LN = CODE.parent / "layered-networks"
sys.path[:0] = [str(CODE), str(LN)]
import stage_d
_config = stage_d.config


def nominal_config(overlay):
    cfg, ov = _config(overlay)
    assert cfg["circuit"]["section"] == "tt_mm", cfg["circuit"]["section"]
    cfg["circuit"]["section"] = "tt"           # the nominal corner: no mismatch
    return cfg, dict(ov, section="tt (nominal, P-36 harness)")


stage_d.config = nominal_config
import arms
O = os.environ["OUTROOT"] + "/XOR3_75839"
sys.exit(arms.cmd_stage_d("sham", f"{O}/calib/PLAN.json", str(LN / "specs/xor3.json"), sys.argv[1], "75839",
                          "eta_k3=0", "overlay=config_inverter_c5.json", "rule=one-port",
                          f"inverters={O}/inv/inverter_gate.json"))
