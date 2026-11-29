#!/bin/bash
# run_calib3.sh : step-3 calibrations of helper H4 (PLAN_STEP3 §2, §7; coordinator's brief points 2-5).
# Seeds in draw order 40182 84620 40160 43683; at most TWO chains (deck -> inverters -> D) at a time;
# s1, s2 together, then s3 and s4 each take the first free slot. Commands = campaign.py steps_chain of 5d02acce for a
# NON-audited instance (no solo). cwd = <FREEZE>/research/layered-networks. D under `timeout -k 10 7200`.
set -u
FREEZE=/home/user/freeze/kr
KIT=/home/user/freeze/kit
NOISE=/home/user/freeze/noise
OUT=/home/user/xor3_H4/calib_H4
WORK=/home/user/xor3_H4/work
PY=/opt/layered-venv/bin/python
L=$FREEZE/research/layered-networks
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $WORK/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$WORK/kernel_build
STATIC=$($PY -c "import json;print(json.load(open('$WORK/ENV.json'))['static_sha256'])")
BL=$OUT/BATCH.log
now() { date -u +%FT%TZ; }

chain() {
  local s=$1 D=$OUT/XOR3_$1
  mkdir -p $D
  local C=$D/COMMANDS.log
  {
    echo "LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256"
    echo "static_sha256=$STATIC"
    echo "LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD"
    echo "cwd=$L"
    echo "uptime -s: $(uptime -s)"
    echo "CHAIN START $(now)"
  } > $C
  step() {  # name argv...
    local name=$1; shift
    echo "ARGV $name: $*" >> $C
    echo "START $name $(now)" >> $C
    local t0=$SECONDS
    "$@" > $D/$name.log 2>&1
    local rc=$?
    echo "END $name rc=$rc wall_s=$((SECONDS-t0)) at $(now)" >> $C
    return $rc
  }
  cd $L
  step deck $PY -B $L/stage_d6.py deck $L/specs/xor3.json $D/deck.spice overlay=config_inverter_c5.json \
    || { echo "CHAIN STOP after deck $(now)" >> $C; return; }
  step inverters $PY -B $L/indeck_noise4.py $KIT/research/circuit/inverter/instances $NOISE/research/layered-networks/noise4_budget.json \
    $D/inv --deck $D/deck.spice --seed $s || { echo "CHAIN STOP after inverters $(now)" >> $C; return; }
  if ! $PY -c "import json,sys;sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)"; then
    echo "CHAIN STOP: inv/K3_BUDGET.json not ok, D refused $(now)" >> $C; return
  fi
  echo "D START $(date -u)" >> $C
  step D timeout -k 10 7200 $PY -B $L/stage_d6.py run $L/specs/xor3.json $D/D $s overlay=config_inverter_c5.json rule=one-port \
    inverters=$D/inv/inverter_gate.json
  echo "CHAIN END $(now)" >> $C
}

echo "[$(now)] batch start, uptime -s $(uptime -s), ENV $LAYERED_ENV_SHA256, static $STATIC" >> $BL
for s in 40182 84620 40160 43683; do
  while [ $(jobs -rp | wc -l) -ge 2 ]; do wait -n; done
  echo "[$(now)] launch chain XOR3_$s" >> $BL
  ( chain $s; echo "[$(now)] chain XOR3_$s returned" >> $BL ) &
  sleep 1
done
wait
echo "[$(now)] batch done" >> $BL
