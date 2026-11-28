#!/bin/bash
# run_seed.sh SEED : deck, inverters, D of XOR3_<SEED>, with the argv of campaign.py Instance.steps_chain at 5d02acce
# (group XOR3, spec specs/xor3.json, overlay config_inverter_c5.json, rule one-port), plus solo=1 on D (see steps.log).
# No seal, no sealpush, no stage N. cwd = the freeze's research/layered-networks, as campaign.py.
set -u
SEED=$1
W=/home/user/xor2_H4
PY=/opt/layered-venv/bin/python
HERE=/home/user/freeze/kr/research/layered-networks
KIT=/home/user/freeze/kit/research/circuit/inverter/instances
BUDGET=/home/user/freeze/noise/research/layered-networks/noise4_budget.json
SP=$HERE/specs/xor3.json
D=$W/XOR3_$SEED
mkdir -p $D
echo "solo=1 by the owner's decision on 2026-11-28, to match step 1; this differs from campaign.py, which adds solo=1 only for d4_audit seeds" >> $D/steps.log
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $W/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$W/kernel_build
cd $HERE
step() {  # name timeout argv...
  local name=$1 to=$2; shift 2
  echo "$*" > $D/$name.cmd
  echo "[$(date -u +%FT%TZ)] start $name" >> $D/steps.log
  local t0=$SECONDS
  timeout $to "$@" > $D/$name.log 2>&1
  local rc=$?
  echo "[$(date -u +%FT%TZ)] end $name rc=$rc wall_s=$((SECONDS-t0))" >> $D/steps.log
  return $rc
}
step deck 120 $PY -B $HERE/stage_d6.py deck $SP $D/deck.spice overlay=config_inverter_c5.json || exit 1
step inverters 3600 $PY -B $HERE/indeck_noise4.py $KIT $BUDGET $D/inv --deck $D/deck.spice --seed $SEED || exit 1
$PY -c "import json,sys;sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" \
  || { echo "inv/K3_BUDGET.json not ok: D refused" >> $D/steps.log; exit 1; }
step D 7200 $PY -B $HERE/stage_d6.py run $SP $D/D $SEED overlay=config_inverter_c5.json rule=one-port \
  inverters=$D/inv/inverter_gate.json solo=1 || exit 1
echo "[$(date -u +%FT%TZ)] chain done" >> $D/steps.log
