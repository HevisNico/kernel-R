#!/bin/bash
# run_replays_97683.sh : the 27 step-3 replays of seed 97683 (H2's seed, handed over to H4 by the owner's decision of
# ~13:10Z; H2 confirmed at 13:19Z "27 markers placed at 13:18:43Z, no START"). grid_replay3.py at 08c0258b (45edfa73...),
# freeze 5d02acce, INSTANCE_DIR = calib_H2/XOR3_97683/D of the public commit 86e2fdfa. At most 4 runs at a time.
# Each run: <case>/argv.txt, <case>/run.log, <case>/RUN.json; runner.log: batch start/end (UTC, hostname, uptime -s)
# and START/END <case> lines. A failed run is not rerun.
set -u
R=/home/user/xor3_H4/replay_H4/from_H2_XOR3_97683
PY=/opt/layered-venv/bin/python
DRV=/home/user/xor3_H4/rp_src/grid_replay3.py
TREE=/home/user/freeze/kr
INST=/home/user/xor3_H4/rp_inst_97683
export PATH=$HOME/.elan/bin:$PATH
LOG=$R/runner.log
now() { date -u +%FT%TZ; }
echo "BATCH START $(now) hostname $(hostname) uptime -s $(uptime -s) pid $$ sid $(ps -o sid= -p $$ | tr -d ' ') driver $(sha256sum $DRV | cut -d' ' -f1)" >> $LOG
RUNS="12.0:0.0:p1first:p2first"
for s in 0.8 1.6 2.4 3.2 4.0 4.8 5.6 6.4 7.2 8.0 8.8 9.6; do RUNS="$RUNS 12.0:$s:p1first:p2first 12.0:$s:p2first:p1first"; done
RUNS="$RUNS 12.2:2.0:p1first:p2first 12.2:2.0:p2first:p1first"
one() {
  local seed=97683 m=$1 sp=$2 o0=$3 o1=$4
  local case=XOR3_${seed}/m${m}_s${sp}_c10${o0}_c11${o1}
  local OUT=$R/runs/$case
  mkdir -p $OUT
  local argv=("$PY" -B "$DRV" "$TREE" "$INST/XOR3_$seed" "$m" "$sp" "$o0" "$o1" "$OUT")
  printf '%s\n' "${argv[*]}" > $OUT/argv.txt
  local t_start=$(now)
  echo "START $case $t_start" >> $LOG
  local t0=$SECONDS
  (cd $OUT && "${argv[@]}" > $OUT/run.log 2>&1)
  local rc=$? w=$((SECONDS-t0)) t_end=$(now)
  echo "END $case rc=$rc wall_s=$w $t_end" >> $LOG
  printf '{"case": "%s", "argv": "%s", "start": "%s", "end": "%s", "rc": %d, "wall_s": %d, "hostname": "%s", "uptime_s": "%s"}\n' \
    "$case" "${argv[*]}" "$t_start" "$t_end" "$rc" "$w" "$(hostname)" "$(uptime -s)" > $OUT/RUN.json
}
for r in $RUNS; do
  IFS=: read m sp o0 o1 <<< "$r"
  while [ $(jobs -rp | wc -l) -ge 4 ]; do wait -n; done
  one $m $sp $o0 $o1 &
done
wait
echo "BATCH END $(now) hostname $(hostname) uptime -s $(uptime -s)" >> $LOG
