#!/bin/bash
# one step-3 replay through the wrapper: one_run.sh IDX
set -u
IDX=$1; B=/home/user/h1_s3r; T=$B/tools
read SEED MEAN SEP O10 O11 NAME KIND < <(python3 -c "import json;r=[json.loads(l) for l in open('$B/RUNS.jsonl')][$IDX];print(r['seed'],r['mean'],r['sep'],r['o10'],r['o11'],r['name'],r['kind'])")
CASE=$(printf '%03d' $IDX)_XOR3_${SEED}_${KIND}_m${MEAN}_s${SEP}_${NAME}; D=$B/runs/$CASE
if [ -e $D/status.json ]; then echo "SKIP $CASE: status.json exists (never rerun silently)"; exit 0; fi
mkdir -p $D
[ "$(sha256sum $T/grid_replay3.py | cut -d' ' -f1)" = 45edfa730d66dfaa500967a97b7dbd8d538c1d0dbe8a63d77d6ddb6fb45e55ee ] || { echo '{"status":"refused: grid_replay3 sha"}' > $D/status.json; echo "END $CASE rc=refused wall_s=0"; exit 1; }
ARGV=(/opt/layered-venv/bin/python -B $T/grid_replay3.py /home/user/freeze $B/inst/XOR3_$SEED $MEAN $SEP $O10 $O11 $D/out)
printf '%s\n' "${ARGV[*]}" > $D/argv.txt
S=$(date -u +%FT%T.%3NZ); t0=$(date +%s.%N)
echo "{\"status\":\"running\",\"start\":\"$S\"}" > $D/status.json
echo "START $CASE $S"
(cd $T && "${ARGV[@]}") > $D/run.log 2>&1; RC=$?
E=$(date -u +%FT%T.%3NZ); W=$(python3 -c "print(round($(date +%s.%N)-$t0,1))")
echo "{\"status\":\"ended\",\"start\":\"$S\",\"end\":\"$E\",\"rc\":$RC,\"wall_s\":$W}" > $D/status.json
echo "END $CASE rc=$RC wall_s=$W start=$S end=$E"
