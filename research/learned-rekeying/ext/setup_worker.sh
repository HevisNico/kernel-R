#!/bin/bash
# Worker set-up for the learned-rekeying extension (development, not preregistered).
#   bash setup_worker.sh REPO WORK
# REPO: the worker's kernel-R clone, checked out at the extension's pinned commit. WORK: a folder outside REPO.
# Idempotent: every step is skipped when its result is already there; WORK/SETUP_OK is written at the end.
# The same steps as research/temperature-study/RUNBOOK_2.sh setup(), plus the SKY130 models in REPO itself (the runs
# of phase 1 import REPO/research/layered-networks, whose session checks REPO/research/circuit/pdk).
# No git commit, no push, no detached process.
set -euo pipefail
REPO=$(cd "$1" && pwd); WORK=$(mkdir -p "$2" && cd "$2" && pwd)
FREEZE=08a14148781db28616636ce7748b0e5dcc2869a3; NOISE=458bc7a6d763127ff2fe0214e2cb79a1a6549f9b
KIT=d599300d51fcf3a1a4c33d103b89827f8ac4da41; PDK=1232782c1b9fab3aacda74d67ce7c92bf7da8105
NGSPICE_SHA=820658317b0b54035208da41936fd6871ce924036e5ea4113a4168b821b7fc45
if ! command -v ngspice >/dev/null || ! command -v zstd >/dev/null; then
  apt-get update -qq && apt-get install -y -qq ngspice zstd > /dev/null
fi
echo "$NGSPICE_SHA  $(command -v ngspice)" | sha256sum -c - > /dev/null
python3 --version | grep -q "3.13.18"
python3 -c "import numpy, matplotlib; assert numpy.__version__ == '2.3.5' and matplotlib.__version__ == '3.10.7'" 2>/dev/null \
  || pip install -q numpy==2.3.5 matplotlib==3.10.7
mkdir -p "$WORK/lean"
if [ ! -x "$WORK/lean/lean-4.35.0-linux/bin/lean" ]; then
  curl -sSL -o "$WORK/lean/lean.tar.zst" https://github.com/leanprover/lean4/releases/download/v4.35.0/lean-4.35.0-linux.tar.zst
  echo "7289597a44543246c9227b8cae501767e095ce17f6d448b95fc4a8dc97268f6d  $WORK/lean/lean.tar.zst" | sha256sum -c - > /dev/null
  tar --zstd -xf "$WORK/lean/lean.tar.zst" -C "$WORK/lean"
fi
echo "bf8d54e4714cc4b03d3f6bb34c83b7202b87e49c8bfcbff6895c085bb90ceb38  $WORK/lean/lean-4.35.0-linux/bin/lean" | sha256sum -c - > /dev/null
for c in $FREEZE $NOISE $KIT; do git -C "$REPO" cat-file -e "$c^{commit}" 2>/dev/null || git -C "$REPO" fetch -q --depth 1 origin "$c"; done
[ -d "$WORK/freeze" ] || git -C "$REPO" worktree add -q --detach "$WORK/freeze" $FREEZE
[ -d "$WORK/noise" ] || git -C "$REPO" worktree add -q --detach "$WORK/noise" $NOISE
[ -d "$WORK/kit" ] || git -C "$REPO" worktree add -q --detach "$WORK/kit" $KIT
if [ ! -d "$WORK/freeze/research/circuit/pdk/.git" ]; then
  (cd "$WORK/freeze/research/circuit" && git init -q pdk && git -C pdk remote add origin \
     https://github.com/efabless/skywater-pdk-libs-sky130_fd_pr && git -C pdk fetch -q --depth 1 origin $PDK \
     && git -C pdk checkout -q FETCH_HEAD)
fi
for d in "$WORK/noise" "$WORK/kit" "$REPO"; do
  [ -d "$d/research/circuit/pdk/.git" ] || git clone -q --shared "$WORK/freeze/research/circuit/pdk" "$d/research/circuit/pdk"
  git -C "$d/research/circuit/pdk" -c advice.detachedHead=false checkout -q $PDK
done
for t in freeze noise kit; do [ -z "$(git -C "$WORK/$t" status --porcelain)" ] || { echo "tree $t not clean"; exit 1; }; done
export PATH=$WORK/lean/lean-4.35.0-linux/bin:$PATH
(cd "$WORK/freeze/research/layered-networks" && python3 -B envcheck_layered4.py > "$WORK/ENVCHECK.json") || true
python3 -c "import json,sys; e=json.load(open('$WORK/ENVCHECK.json')); sys.exit(0 if e.get('ok') else 1)" \
  || { echo "envcheck_layered4.py is not ok: see $WORK/ENVCHECK.json"; exit 1; }
[ -d "$WORK/kernel_build" ] || (cd "$WORK/freeze/research/layered-networks" && \
  python3 -B -c "import sys; sys.path.insert(0, '.'); import campaign; campaign.build_kernel('$WORK')")
date -u +%FT%TZ > "$WORK/SETUP_OK"
echo "SETUP_OK $(cat "$WORK/SETUP_OK")"
