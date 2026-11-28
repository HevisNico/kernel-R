#!/bin/bash
# H1 calibration of one XOR3 seed: deck, inverters, D, with argv exactly as campaign.py steps_chain builds them
# with solo=1 (the owner's decision of 2026-11-28); no seal, no sealpush, no stage N.
set -u
SEED=$1
PY=/opt/layered-venv/bin/python
HERE=/home/user/freeze/research/layered-networks
ROOT=/home/user/h1out
D=$ROOT/XOR3_$SEED
mkdir -p $D
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $ROOT/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$ROOT/kernel_build
CMDS=$D/COMMANDS.txt
echo "# cwd $HERE; env added: LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD" > $CMDS
echo "# solo=1 by the owner's decision on 2026-11-28, to match step 1; this differs from campaign.py, which adds solo=1 only for d4_audit seeds" >> $CMDS
echo "# fresh run: new deck, new inverters, new D/ (the aborted no-solo attempt, stopped during inverters at 2026-11-28T16:25:30Z before stage D, is kept in /home/user/h1aborted/aborted_nosolo/)" >> $CMDS
step() { name=$1; shift
  echo "$name: $*" >> $CMDS
  s=$(date -u +%FT%TZ); t0=$(date +%s)
  (cd $HERE && "$@") > $D/$name.log 2>&1; rc=$?
  echo "#   $name rc=$rc started=$s wall_s=$(( $(date +%s)-t0 ))" >> $CMDS
  [ $rc -eq 0 ] || { echo "STOP at $name rc=$rc" >> $CMDS; exit $rc; }
}
step deck $PY -B $HERE/stage_d6.py deck $HERE/specs/xor3.json $D/deck.spice overlay=config_inverter_c5.json
step inverters $PY -B $HERE/indeck_noise4.py /home/user/kit/research/circuit/inverter/instances /home/user/noise/research/layered-networks/noise4_budget.json $D/inv --deck $D/deck.spice --seed $SEED
python3 -c "import json,sys;sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || { echo "STOP: inv/K3_BUDGET.json not ok" >> $CMDS; exit 1; }
step D $PY -B $HERE/stage_d6.py run $HERE/specs/xor3.json $D/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$D/inv/inverter_gate.json solo=1
echo "# DONE" >> $CMDS
