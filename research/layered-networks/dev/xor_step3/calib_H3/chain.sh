#!/bin/bash
# XOR step 3 calibration, helper H3: one chain (deck -> inverters -> D) for SEED, with the campaign.py steps_chain
# argv of 5d02acce for a NON-audited instance (no solo), D under `timeout -k 10 7200`.
set -u
SEED=$1
B=/home/user/xor3_H3/calib_H3
PY=/opt/layered-venv/bin/python
FREEZE=/home/user/dev
KIT=/home/user/kit
NOISE=/home/user/noise
OUT=$B
LN=$FREEZE/research/layered-networks
D=$OUT/XOR3_$SEED
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(sha256sum $B/ENV.json | cut -d' ' -f1)
export LAYERED_KERNEL_BUILD=$B/kernel_build
STATIC=$(python3 -I -c "import json;print(json.load(open('$B/ENV.json'))['static_sha256'])")
if [ -e $B/STOP ]; then echo "$(date -u +%FT%TZ) XOR3_$SEED not started: STOP present ($(cat $B/STOP))" >> $B/NOT_STARTED.log; exit 0; fi
mkdir $D || { echo "refused: $D exists" >> $B/NOT_STARTED.log; exit 1; }
L=$D/COMMANDS.log; TM=$D/D_TIMING
note(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
UP0=$(uptime -s)
echo "LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256" >> $L
echo "static_sha256=$STATIC" >> $L
echo "LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD" >> $L
echo "cwd=$LN" >> $L
echo "uptime -s=$UP0" >> $L
note "CHAIN START XOR3_$SEED (helper H3)"
echo "attempt 1, helper H3, seed $SEED, chain start $(date -u +%FT%TZ), wait 0 s (own seed)" > $TM
outcome=""
run(){ # name, argv...
  local name=$1; shift
  note "ARGV $name: $*"
  local t0=$(date -u +%FT%TZ) s0=$(date +%s)
  [ "$name" = D ] && note "D START $(date -u +%FT%TZ)"
  (cd $LN && "$@") > $D/$name.log 2>&1
  local rc=$? w=$(( $(date +%s)-s0 ))
  echo "END $name rc=$rc wall_s=$w" >> $L
  echo "$name start $t0 end $(date -u +%FT%TZ) rc=$rc wall_s=$w" >> $TM
  RC=$rc; W=$w
}
classify(){ # step
  local up=$(uptime -s)
  if [ "$up" != "$UP0" ]; then outcome="interruption: uptime -s changed ($UP0 -> $up) during $1"
  elif [ $RC -eq 124 ] || { [ $RC -eq 137 ] && [ $W -ge 7200 ]; }; then outcome="timeout ($1 rc=$RC wall_s=$W): not calibrated"
  elif { [ $RC -eq 137 ] || [ $RC -eq 143 ]; } && [ $W -lt 7200 ]; then outcome="interruption: $1 rc=$RC wall_s=$W (killed from outside); last log line: $(tail -n1 $D/$1.log 2>/dev/null)"
  else outcome="seed-specific failure: $1 rc=$RC wall_s=$W; last log line: $(tail -n1 $D/$1.log 2>/dev/null)"; fi
  case "$outcome" in interruption*) echo "$(date -u +%FT%TZ) XOR3_$SEED $outcome" > $B/STOP; dmesg 2>/dev/null | tail -n 5 >> $L;; esac
}
run deck $PY -B $LN/stage_d6.py deck $LN/specs/xor3.json $OUT/XOR3_$SEED/deck.spice overlay=config_inverter_c5.json
if [ $RC -ne 0 ]; then classify deck; else
run inverters $PY -B $LN/indeck_noise4.py $KIT/research/circuit/inverter/instances $NOISE/research/layered-networks/noise4_budget.json $OUT/XOR3_$SEED/inv --deck $OUT/XOR3_$SEED/deck.spice --seed $SEED
if [ $RC -ne 0 ]; then classify inverters; else
if ! python3 -I -c "import json,sys; sys.exit(0 if json.load(open('$D/inv/K3_BUDGET.json')).get('ok') else 1)"; then outcome="seed-specific failure: inv/K3_BUDGET.json is not ok (campaign.py refuses D)"; else
run D timeout -k 10 7200 $PY -B $LN/stage_d6.py run $LN/specs/xor3.json $OUT/XOR3_$SEED/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$OUT/XOR3_$SEED/inv/inverter_gate.json
if [ $RC -ne 0 ]; then classify D
else st=$(python3 -I -c "import json;print(json.load(open('$D/D/record.json'))['status'])" 2>/dev/null)
  if [ "$st" = done ]; then outcome="done: rc 0, D/record.json present, status done"; else outcome="seed-specific failure: D rc 0 but record status '$st'"; fi
fi; fi; fi; fi
note "OUTCOME $outcome"
echo "outcome: $outcome" >> $TM
