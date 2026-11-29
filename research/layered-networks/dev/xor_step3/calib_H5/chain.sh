#!/bin/bash
# H5 step-3 chain for one seed: deck -> inverters -> D (PLAN_STEP3, brief point 2). campaign.py steps_chain of 5d02acce,
# non-audited instance, NO solo. cwd = FREEZE/research/layered-networks. D under timeout -k 10 7200.
case "$1" in 84377|75187) [ "${H5_DETACHED:-}" = 1 ] || { echo "deferred: $1 is launched detached (setsid nohup, H5_DETACHED=1)"; exit 0; };; esac
set -u
SEED=$1; OUT=/home/user/h5_step3/calib_H5; LOC=/home/user/h5_step3/local
FREEZE=/home/user/freeze; KIT=/home/user/kit; NOISE=/home/user/noise; PY=/opt/layered-venv/bin/python
L=$FREEZE/research/layered-networks; I=$OUT/XOR3_$SEED; mkdir -p $I
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $OUT/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$LOC/kernel_build
C=$I/COMMANDS.log; T=$I/D_TIMING.txt
STATIC=$($PY -I -c "import json;print(json.load(open('$OUT/ENV.json'))['static_sha256'])")
{ echo "LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256"; echo "static_sha256=$STATIC"; echo "LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD"
  echo "cwd=$L"; echo "uptime_s at chain start=$(uptime -s)"; echo "chain start $(date -u +%FT%TZ)"; } > $C
run() { name=$1; shift; echo "## $name" >> $C; printf '%q ' "$@" >> $C; echo >> $C
  [ "$name" = D ] && echo "D start $(date -u +%FT%TZ)" >> $C
  st=$(date -u +%FT%TZ); t0=$(date +%s); echo "$name start $st uptime_s=$(uptime -s)" >> $T
  (cd $L && "$@") > $I/$name.log 2>&1; rc=$?; w=$(( $(date +%s)-t0 ))
  echo "END $name rc=$rc wall_s=$w" >> $C; echo "$name end $(date -u +%FT%TZ) rc=$rc wall_s=$w uptime_s=$(uptime -s)" >> $T; return $rc; }
run deck $PY -B $L/stage_d6.py deck $L/specs/xor3.json $I/deck.spice overlay=config_inverter_c5.json || exit 21
run inverters $PY -B $L/indeck_noise4.py $KIT/research/circuit/inverter/instances $NOISE/research/layered-networks/noise4_budget.json $I/inv --deck $I/deck.spice --seed $SEED || exit 22
$PY -I -c "import json,sys; sys.exit(0 if json.load(open('$I/inv/K3_BUDGET.json')).get('ok') else 1)" || { echo "inv/K3_BUDGET.json not ok: chain stops (campaign.py)" | tee -a $C >> $T; exit 23; }
run D timeout -k 10 7200 $PY -B $L/stage_d6.py run $L/specs/xor3.json $I/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$I/inv/inverter_gate.json || exit 24
echo "chain end $(date -u +%FT%TZ)" >> $C
