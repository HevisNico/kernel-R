#!/bin/bash
# H1 step 3: one chain (deck -> inverters -> D) for one seed, the coordinator's three commands verbatim.
#   chain.sh SEED OUTDIR   (OUTDIR = <batch>/XOR3_<seed> parent, i.e. <OUT>)
set -u
SEED=$1; OUT=$2; S=$OUT/XOR3_$SEED
PY=/opt/layered-venv/bin/python; FREEZE=/home/user/freeze; KIT=/home/user/kit; NOISE=/home/user/noise; HERE=$FREEZE/research/layered-networks
export PATH=$HOME/.elan/bin:$PATH
export LAYERED_ENV_SHA256=$(cat /home/user/h1_s3/root/LAYERED_ENV_SHA256)
export LAYERED_KERNEL_BUILD=/home/user/h1_s3/root/kernel_build
[ -e $S ] && { echo "refused: $S exists (fresh folders only)"; exit 2; }
mkdir -p $S; L=$S/COMMANDS.log; TM=$S/D_TIMING
{ echo "# LAYERED_ENV_SHA256=$LAYERED_ENV_SHA256 (sha256 of /home/user/h1_s3/root/ENV.json, as campaign.py set_env)"; echo "# static_sha256=$(python3 -c "import json;print(json.load(open('/home/user/h1_s3/root/ENV.json'))['static_sha256'])")"; echo "# LAYERED_KERNEL_BUILD=$LAYERED_KERNEL_BUILD"; echo "# cwd=$HERE"; echo "# uptime -s: $(uptime -s)"; echo "# chain start $(date -u +%FT%T.%3NZ)"; } > $L
echo "attempt 1, seed $SEED, chain start $(date -u +%FT%T.%3NZ)" > $TM
step() { name=$1; shift
  echo "$name: $*" >> $L
  s=$(date -u +%FT%T.%3NZ); t0=$(date +%s.%N); echo "START $name $s" >> $L
  (cd $HERE && "$@") > $S/$name.log 2>&1; rc=$?
  e=$(date -u +%FT%T.%3NZ); w=$(python3 -c "print(round($(date +%s.%N)-$t0,1))")
  echo "END $name rc=$rc wall_s=$w" >> $L; echo "$name start=$s end=$e rc=$rc wall_s=$w" >> $TM
  return $rc
}
step deck $PY -B $HERE/stage_d6.py deck $HERE/specs/xor3.json $S/deck.spice overlay=config_inverter_c5.json || { echo "outcome: deck failed" >> $TM; exit 1; }
step inverters $PY -B $HERE/indeck_noise4.py $KIT/research/circuit/inverter/instances $NOISE/research/layered-networks/noise4_budget.json $S/inv --deck $S/deck.spice --seed $SEED || { echo "outcome: inverters failed" >> $TM; exit 1; }
echo "D start (date -u): $(date -u +%FT%T.%3NZ)" >> $L
step D timeout -k 10 7200 $PY -B $HERE/stage_d6.py run $HERE/specs/xor3.json $S/D $SEED overlay=config_inverter_c5.json rule=one-port inverters=$S/inv/inverter_gate.json
rc=$?; echo "# chain end $(date -u +%FT%T.%3NZ) D rc=$rc" >> $L
