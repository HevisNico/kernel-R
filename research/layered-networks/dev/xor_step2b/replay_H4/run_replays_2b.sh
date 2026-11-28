#!/bin/bash
# run_replays_2b.sh : the 44 step-2b replays of helper H4 (seeds 74900, 55211; PLAN_STEP2B, seal 29d1ec4b), grid_replay3.py
# at 08c0258b (sha256 45edfa73...), freeze 5d02acce, INSTANCE_DIR = the official calibration record pushed at d8f4a5b3.
# At most 4 at a time. Each run: OUT/argv.txt, OUT/run.log, OUT/times.txt (start, end UTC, rc). A failed run is not rerun.
set -u
W=/home/user/xor2_H4
PY=/opt/layered-venv/bin/python
DRV=$W/rp_src/grid_replay3.py
TREE=/home/user/freeze/kr
RUNS="12.0:2.4:p1first:p2first 12.0:2.4:p2first:p1first 12.0:3.2:p1first:p2first 12.0:3.2:p2first:p1first 12.0:4.0:p1first:p2first 12.0:4.0:p2first:p1first 12.0:4.8:p1first:p2first 12.0:4.8:p2first:p1first 12.0:5.6:p1first:p2first 12.0:5.6:p2first:p1first 12.0:6.4:p1first:p2first 12.0:6.4:p2first:p1first 12.0:7.2:p1first:p2first 12.0:7.2:p2first:p1first 12.0:8.0:p1first:p2first 12.0:8.0:p2first:p1first 12.0:8.8:p1first:p2first 12.0:8.8:p2first:p1first 12.0:9.6:p1first:p2first 12.0:9.6:p2first:p1first 12.0:1.6:p1first:p2first 12.0:1.6:p2first:p1first"
export PATH=$HOME/.elan/bin:$PATH
one() {
  local s=$1 m=$2 sp=$3 o0=$4 o1=$5
  local OUT=$W/replays2b/XOR3_$s/m${m}_s${sp}_c10${o0}_c11${o1}
  mkdir -p $OUT
  local argv=("$PY" -B "$DRV" "$TREE" "$W/rp2b_inst/XOR3_$s" "$m" "$sp" "$o0" "$o1" "$OUT")
  printf '%s\n' "${argv[*]}" > $OUT/argv.txt
  local t0=$(date -u +%FT%TZ)
  (cd $OUT && "${argv[@]}" > $OUT/run.log 2>&1)
  local rc=$?
  printf 'start %s\nend %s\nrc %s\n' "$t0" "$(date -u +%FT%TZ)" "$rc" > $OUT/times.txt
  echo "[$(date -u +%FT%TZ)] XOR3_$s m$m s$sp $o0 $o1 rc=$rc" >> $W/replays2b/runs.log
}
mkdir -p $W/replays2b
echo "[$(date -u +%FT%TZ)] start, driver sha256 $(sha256sum $DRV | cut -d' ' -f1)" >> $W/replays2b/runs.log
for s in 74900 55211; do
  for r in $RUNS; do
    IFS=: read m sp o0 o1 <<< "$r"
    while [ $(jobs -rp | wc -l) -ge 4 ]; do wait -n; done
    one $s $m $sp $o0 $o1 &
  done
done
wait
echo "[$(date -u +%FT%TZ)] all done" >> $W/replays2b/runs.log
