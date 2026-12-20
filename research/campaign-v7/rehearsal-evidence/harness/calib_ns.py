"""Scratch measurement harness (published with the rehearsal evidence): arms.py calib for seed S with the calibration noise seed replaced
by NS (noise2.noise_seed patched); everything else as the rehearsal's calib step.
Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
"""
import os
import sys
from pathlib import Path
CODE = Path(os.environ["REPO"] + "/research/campaign-v7")
sys.path[:0] = [str(CODE), str(CODE.parent / "layered-networks")]
import noise2
ns = int(sys.argv[1])
noise2.noise_seed = lambda seed, rnd: ns
import arms
arms.cmd_calib(*sys.argv[2:])
