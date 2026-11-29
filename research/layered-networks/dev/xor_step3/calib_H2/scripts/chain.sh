#!/bin/bash
# XOR step 3, helper H2: one calibration chain (deck -> inverters -> D) of one XOR3 seed, PLAN_STEP3.md section 2, with the
# coordinator's three argv (campaign.py steps_chain at 5d02acce for a NON-audited instance, no solo).
# Args: SEED QUEUED_EPOCH (when the scheduler queued it). cwd = <FREEZE>/research/layered-networks.
set -u
SEED=$1; QUEUED=$2
FREEZE=/home/user/dev; KIT=/home/user/kit; NOISE=/home/user/noise; OUT=/home/user/xor_step3_H2/calib_H2
PY=/opt/layered-venv/bin/python
D=$OUT/XOR3_$SEED; L=$D/COMMANDS.log; T=$D/D_TIMING.txt
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $OUT/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=/home/user/xor_step3_H2/work/kernel_build
mkdir -p $D
cd $FREEZE/research/layered-networks
now() { date -u +%FT%TZ; }
START=$(now); WAIT=$(( $(date +%s) - QUEUED ))
{ echo "# XOR step 3, helper H2, seed $SEED (chain started $START, waited ${WAIT} s in the queue)"
  echo "# LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 (sha256 of $OUT/ENV.json, as campaign.py does)"
  echo "# static_sha256=$(python3 -c "import json;print(json.load(open('$OUT/ENV.json'))['static_sha256'])")"
  echo "# LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD"
  echo "# uptime -s: $(uptime -s)"
  echo "# cwd: $PWD"
  echo "# solo: not given (non-audited instance, PLAN_STEP3 section 2)"; } > $L
echo "seed $SEED; queued_utc $(date -u -d @$QUEUED +%FT%TZ); chain_start_utc $START; wait_s $WAIT; uptime_s_at_start $(uptime -s)" > $T
step() {   # name argv...
  local name=$1; shift
  local s=$(now); local t0=$(date +%s)
  [ "$name" = D ] && echo "# D start (date -u): $s" >> $L
  { echo "# START $name $s"; printf '%q ' "$@"; echo; } >> $L
  "$@" > $D/$name.log 2>&1
  local rc=$?
  local w=$(( $(date +%s) - t0 )); local e=$(now)
  echo "END $name rc=$rc wall_s=$w" >> $L
  echo "$name start_utc $s end_utc $e rc $rc wall_s $w" >> $T
  RC=$rc; WALL=$w
}
classify() {   # step name -> outcome
  if [ $RC -eq 0 ]; then echo ok
  elif [ $1 = D ] && { [ $RC -eq 124 ] || { [ $RC -eq 137 ] && [ $WALL -ge 7200 ]; }; }; then echo timeout
  elif { [ $RC -eq 137 ] || [ $RC -eq 143 ]; } && [ $WALL -lt 7200 ]; then echo interruption
  else echo seed-specific-failure; fi
}
finish() { echo "outcome $1${2:+ ($2)}; chain_end_utc $(now); uptime_s_at_end $(uptime -s)" >> $T; echo "# OUTCOME $1${2:+ ($2)}" >> $L; echo $1 > $D/OUTCOME; exit 0; }
step deck $PY -B $FREEZE/research/layered-networks/stage_d6.py deck $FREEZE/research/layered-networks/specs/xor3.json $OUT/XOR3_$SEED/deck.spice overlay=config_inverter_c5.json
o=$(classify deck); [ $o = ok ] || finish $o "deck rc=$RC wall_s=$WALL"
step inverters $PY -B $FREEZE/research/layered-networks/indeck_noise4.py $KIT/research/circuit/inverter/instances $NOISE/research/layered-networks/noise4_budget.json $OUT/XOR3_$SEED/inv --deck $OUT/XOR3_$SEED/deck.spice --seed $SEED
o=$(classify inverters); [ $o = ok ] || finish $o "inverters rc=$RC wall_s=$WALL"
$PY -c "import json,sys; sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)" || finish seed-specific-failure "inv/K3_BUDGET.json not ok"
step D timeout -k 10 7200 $PY -B $FREEZE/research/layered-networks/stage_d6.py run $FREEZE/research/layered-networks/specs/xor3.json $OUT/XOR3_$SEED/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$OUT/XOR3_$SEED/inv/inverter_gate.json
o=$(classify D); [ $o = ok ] || finish $o "D rc=$RC wall_s=$WALL"
st=$($PY -c "import json;print(json.load(open('$D/D/record.json'))['status'])" 2>/dev/null || echo "no record.json")
[ "$st" = done ] && finish done "rc 0, D/record.json present, status done" || finish seed-specific-failure "D rc 0 but status: $st"
