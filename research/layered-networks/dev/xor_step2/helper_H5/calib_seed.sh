#!/bin/bash
# H5 calibration, PLAN_STEP2 §2: argv exactly as campaign.py steps_chain() (freeze 5d02acce), deck, inverters, D only.
# No seal, no sealpush, no stage N. solo=1 by the owner's decision on 2026-11-28 (to match step 1); campaign.py adds it only for d4_audit seeds.
set -u
ROOT=$1; SEED=$2
PY=/opt/layered-venv/bin/python
HERE=/home/user/freeze/research/layered-networks
KIT=/home/user/kit/research/circuit/inverter/instances
BUDGET=/home/user/noise/research/layered-networks/noise4_budget.json
SP=$HERE/specs/xor3.json; OV=config_inverter_c5.json; RULE=one-port
D=$ROOT/XOR3_$SEED; mkdir -p $D
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $ROOT/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$ROOT/kernel_build
CMDS=$D/COMMANDS.txt
step() { name=$1; shift; echo "## $name  cwd=$HERE  env+ LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD" >> $CMDS
  printf '%q ' "$@" >> $CMDS; echo >> $CMDS
  t0=$(date +%s); echo "$name start $(date -u +%FT%TZ)" >> $D/TIMES.txt
  (cd $HERE && "$@") > $D/$name.log 2>&1; rc=$?
  echo "$name end $(date -u +%FT%TZ) rc=$rc secs=$(( $(date +%s)-t0 ))" >> $D/TIMES.txt; return $rc; }
step deck $PY -B $HERE/stage_d6.py deck $SP $D/deck.spice overlay=$OV || exit 11
step inverters $PY -B $HERE/indeck_noise4.py $KIT $BUDGET $D/inv --deck $D/deck.spice --seed $SEED || exit 12
$PY -I -c "import json,sys; sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || { echo "inv/K3_BUDGET.json not ok: chain stops (campaign.py)" >> $D/TIMES.txt; exit 13; }
step D $PY -B $HERE/stage_d6.py run $SP $D/D $SEED overlay=$OV rule=$RULE inverters=$D/inv/inverter_gate.json solo=1 || exit 14
echo ALL_DONE >> $D/TIMES.txt
