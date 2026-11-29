#!/bin/bash
# run_replays_step3.sh : the 108 step-3 replays of helper H4 (seeds 40182 84620 40160 43683; PLAN_STEP3, seal 11ef35a9).
# grid_replay3.py at 08c0258b (sha256 45edfa73...), freeze 5d02acce, INSTANCE_DIR = calib_H4/XOR3_<seed>/D of 343f4f9d.
# At most 4 runs at a time. Waits for the file GO before the first run (so the detach proof is taken first).
# Each run: <case>/argv.txt, <case>/run.log, and in runs.log: START <case> <UTC> / END <case> rc=<rc> wall_s=<s> <UTC>.
# A failed run is not rerun.
set -u
R=/home/user/xor3_H4/replay_H4
PY=/opt/layered-venv/bin/python
DRV=/home/user/xor3_H4/rp_src/grid_replay3.py
TREE=/home/user/freeze/kr
INST=/home/user/xor3_H4/rp_inst
export PATH=$HOME/.elan/bin:$PATH
LOG=$R/runs.log
now() { date -u +%FT%TZ; }
while [ ! -f $R/GO ]; do sleep 2; done
echo "[$(now)] runner start pid $$ sid $(ps -o sid= -p $$ | tr -d ' '), driver sha256 $(sha256sum $DRV | cut -d' ' -f1), uptime -s $(uptime -s)" >> $LOG
RUNS="12.0:0.0:p1first:p2first"
for s in 0.8 1.6 2.4 3.2 4.0 4.8 5.6 6.4 7.2 8.0 8.8 9.6; do RUNS="$RUNS 12.0:$s:p1first:p2first 12.0:$s:p2first:p1first"; done
RUNS="$RUNS 12.2:2.0:p1first:p2first 12.2:2.0:p2first:p1first"
one() {
  local seed=$1 m=$2 sp=$3 o0=$4 o1=$5
  local case=XOR3_${seed}/m${m}_s${sp}_c10${o0}_c11${o1}
  local OUT=$R/runs/$case
  mkdir -p $OUT
  local argv=("$PY" -B "$DRV" "$TREE" "$INST/XOR3_$seed" "$m" "$sp" "$o0" "$o1" "$OUT")
  printf '%s\n' "${argv[*]}" > $OUT/argv.txt
  echo "START $case $(now)" >> $LOG
  local t0=$SECONDS
  (cd $OUT && "${argv[@]}" > $OUT/run.log 2>&1)
  local rc=$?
  echo "END $case rc=$rc wall_s=$((SECONDS-t0)) $(now)" >> $LOG
}
for seed in 40182 84620 40160 43683; do
  for r in $RUNS; do
    IFS=: read m sp o0 o1 <<< "$r"
    while [ $(jobs -rp | wc -l) -ge 4 ]; do wait -n; done
    one $seed $m $sp $o0 $o1 &
  done
done
wait
echo "[$(now)] all done" >> $LOG
