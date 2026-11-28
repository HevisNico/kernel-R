#!/bin/bash
# H1: stage D only (rerun after the container restart), the same argv as before, solo=1.
set -u
SEED=$1; PY=/opt/layered-venv/bin/python; HERE=/home/user/freeze/research/layered-networks; ROOT=/home/user/h1out; D=$ROOT/XOR3_$SEED
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $ROOT/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$ROOT/kernel_build
CMDS=$D/COMMANDS.txt
python3 -c "import json,sys;sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || { echo "STOP: inv/K3_BUDGET.json not ok" >> $CMDS; exit 1; }
argv=($PY -B $HERE/stage_d6.py run $HERE/specs/xor3.json $D/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$D/inv/inverter_gate.json solo=1)
echo "D: ${argv[*]}" >> $CMDS
s=$(date -u +%FT%TZ); t0=$(date +%s)
(cd $HERE && "${argv[@]}") > $D/D.log 2>&1; rc=$?
echo "#   D rc=$rc started=$s wall_s=$(( $(date +%s)-t0 ))" >> $CMDS
[ $rc -eq 0 ] && echo "# DONE" >> $CMDS
