#!/bin/bash
# XOR step 2, helper H3: calibration (PLAN_STEP2.md §2) of one seed, by hand, with the argv of campaign.py
# steps_chain (deck, inverters, D) plus solo=1. No seal, no seal push, no stage N.
set -u
SEED=$1
R=/home/user/xor2_H3
PY=/opt/layered-venv/bin/python
HERE=/home/user/dev/research/layered-networks
KIT=/home/user/kit/research/circuit/inverter/instances
BUDGET=/home/user/noise/research/layered-networks/noise4_budget.json
SP=$HERE/specs/xor3.json
OV=config_inverter_c5.json
D=$R/XOR3_$SEED
mkdir -p $D
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $R/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$R/kernel_build
L=$D/COMMANDS.log
note(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
note "seed $SEED; LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD; cwd $HERE"
note "solo=1 by the owner's decision on 2026-11-28, to match step 1; this differs from campaign.py, which adds solo=1 only for d4_audit seeds"
step(){ name=$1; shift; note "START $name: $*"; t0=$(date +%s); (cd $HERE && "$@") > $D/$name.log 2>&1; rc=$?; note "END $name rc=$rc wall_s=$(( $(date +%s)-t0 ))"; return $rc; }
step deck $PY -B $HERE/stage_d6.py deck $SP $D/deck.spice overlay=$OV || exit 1
step inverters $PY -B $HERE/indeck_noise4.py $KIT $BUDGET $D/inv --deck $D/deck.spice --seed $SEED || exit 1
$PY -I -c "import json,sys; sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || { note "inv/K3_BUDGET.json not ok: D refused"; exit 1; }
step D $PY -B $HERE/stage_d6.py run $SP $D/D $SEED overlay=$OV rule=one-port inverters=$D/inv/inverter_gate.json solo=1
note "DONE"
