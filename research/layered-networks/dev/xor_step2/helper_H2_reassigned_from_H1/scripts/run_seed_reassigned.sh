#!/bin/bash
# XOR step 2, helper H2: stage-D calibration of one XOR3 seed with the freeze 5d02acce (PLAN_STEP2.md section 2).
# The argv are campaign.py's steps_chain (deck, inverters, D), with PY=/opt/layered-venv/bin/python and cwd = the freeze's
# research/layered-networks. The children's environment adds LAYERED_ENV_SHA256 and LAYERED_KERNEL_BUILD, as campaign.py does.
# solo=1 by the owner's decision on 2026-11-28, to match step 1; this differs from campaign.py, which adds solo=1 only for d4_audit seeds.
# No stage N, no seal, no seal push.
# Reassigned seed (PLAN_STEP2 section 8). The D step runs under GNU timeout: SIGTERM to its process group (the python and its ngspice) at 7200 s, SIGKILL 30 s later; rc 124 = timeout.
set -u
SEED=$1
ROOT=/home/user/xor_step2_H2/out_reassigned
D=$ROOT/XOR3_$SEED
PY=/opt/layered-venv/bin/python
HERE=/home/user/dev/research/layered-networks
KIT=/home/user/kit/research/circuit/inverter/instances
BUDGET=/home/user/noise/research/layered-networks/noise4_budget.json
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_KERNEL_BUILD=$ROOT/kernel_build
export LAYERED_ENV_SHA256=$(sha256sum $ROOT/ENV.json | cut -d' ' -f1)
mkdir -p $D
cd $HERE
L=$D/COMMANDS.log
step() {   # name, argv...
  local name=$1; shift
  { echo "# $(date -u +%FT%TZ) step $name, cwd $PWD"; echo "# env added: LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD"; printf '%q ' "$@"; echo; } >> $L
  local t0=$(date +%s)
  "$@" > $D/$name.log 2>&1
  local rc=$?
  echo "# $(date -u +%FT%TZ) step $name rc=$rc wall_s=$(( $(date +%s) - t0 ))" >> $L
  return $rc
}
echo "# solo=1 by the owner's decision on 2026-11-28, to match step 1; this differs from campaign.py, which adds solo=1 only for d4_audit seeds" >> $L
step deck $PY -B $HERE/stage_d6.py deck $HERE/specs/xor3.json $D/deck.spice overlay=config_inverter_c5.json || exit 1
step inverters $PY -B $HERE/indeck_noise4.py $KIT $BUDGET $D/inv --deck $D/deck.spice --seed $SEED || exit 2
$PY -c "import json,sys; sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || { echo "# inv/K3_BUDGET.json not ok: stop" >> $L; exit 3; }
step D timeout -s TERM -k 30 7200 $PY -B $HERE/stage_d6.py run $HERE/specs/xor3.json $D/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$D/inv/inverter_gate.json solo=1 || exit 4
echo "# $(date -u +%FT%TZ) done" >> $L
