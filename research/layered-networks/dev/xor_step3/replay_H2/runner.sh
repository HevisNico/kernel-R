#!/bin/bash
# XOR step 3 replays, helper H2: the 108 runs (27 per seed), at most 4 at a time, each through run_case().
# grid_replay3.py at 08c0258b (sha256 45edfa73...), freeze 5d02acce, instance dirs from 86e2fdfa calib_H2/XOR3_<seed>/.
set -u
R=/home/user/xor_step3_H2/replay_H2
PY=/opt/layered-venv/bin/python; DRV=/home/user/xor_step2_H2/seal/grid_replay3.py; FREEZE=/home/user/dev
INSTROOT=/home/user/xor_step3_H2/inst_replay
export PATH=$HOME/.elan/bin:$PATH
run_case() {   # SEED MEAN SEP O10 O11
  local seed=$1 mean=$2 sep=$3 o0=$4 o1=$5
  local name=XOR3_${seed}_m${mean}_s${sep}_c10${o0}_c11${o1}; local out=$R/runs/$name
  [ -f $R/runs/$name.end ] && { echo "SKIP $name (already ended)"; return; }
  mkdir -p $out; local s=$(date -u +%FT%TZ); local t0=$(date +%s)
  local argv=("$PY" -B "$DRV" "$FREEZE" "$INSTROOT/XOR3_$seed" "$mean" "$sep" "$o0" "$o1" "$out")
  { echo "START $name $s"; printf '%q ' "${argv[@]}"; echo; } > $R/runs/$name.argv
  (cd $R/runs && "${argv[@]}" > $out.log 2>&1); local rc=$?
  local w=$(( $(date +%s) - t0 )); local e=$(date -u +%FT%TZ)
  local raw=none; [ -f $out/replay.raw ] && raw=$(sha256sum $out/replay.raw | cut -d' ' -f1)
  local di=$(python3 -c "import json;print(json.load(open('$out/replay.json'))['deck_identical'])" 2>/dev/null || echo none)
  echo "END $name rc=$rc wall_s=$w start_utc=$s end_utc=$e deck_identical=$di raw_sha256=$raw" | tee $R/runs/$name.end
}
export -f run_case; export R PY DRV FREEZE INSTROOT
echo "$(date -u +%FT%TZ) runner start pid $$ sid $(ps -o sid= -p $$ | tr -d ' ') uptime -s $(uptime -s)"
mkdir -p $R/runs
until [ -f $R/GO ]; do sleep 1; done; echo "$(date -u +%FT%TZ) GO found, starting runs"
xargs -P 4 -L 1 bash -c 'run_case "$@"' _ < $R/JOBS.txt
echo "$(date -u +%FT%TZ) runner end; END lines: $(ls $R/runs/*.end 2>/dev/null | wc -l)"
