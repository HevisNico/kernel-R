#!/bin/bash
# one step-2b replay: one_run.sh IDX  (reads RUNS.jsonl; writes runs/<name>/{argv.txt,status.json,run.log,replay.json,replay.raw})
set -u
IDX=$1; B=/home/user/h1_2b; T=$B/tools
read SEED MEAN SEP O10 O11 NAME KIND < <(python3 -c "import json,sys;r=[json.loads(l) for l in open('$B/RUNS.jsonl')][$IDX];print(r['seed'],r['mean'],r['sep'],r['o10'],r['o11'],r['name'],r['kind'])")
D=$B/runs/$(printf '%02d' $IDX)_XOR3_${SEED}_${KIND}_m${MEAN}_s${SEP}_${NAME}
if [ -e $D/status.json ]; then echo "SKIP $IDX: $D/status.json exists (never rerun silently)"; exit 0; fi
mkdir -p $D
[ "$(sha256sum $T/grid_replay3.py | cut -d' ' -f1)" = 45edfa730d66dfaa500967a97b7dbd8d538c1d0dbe8a63d77d6ddb6fb45e55ee ] || { echo '{"status":"refused: grid_replay3 sha"}' > $D/status.json; exit 1; }
ARGV=(/opt/layered-venv/bin/python -B $T/grid_replay3.py /home/user/freeze $B/inst/XOR3_$SEED $MEAN $SEP $O10 $O11 $D/out)
printf '%s\n' "${ARGV[*]}" > $D/argv.txt
S=$(date -u +%FT%T.%3NZ)
echo "{\"status\":\"running\",\"start\":\"$S\"}" > $D/status.json
(cd $T && "${ARGV[@]}") > $D/run.log 2>&1; RC=$?
E=$(date -u +%FT%T.%3NZ)
echo "{\"status\":\"ended\",\"start\":\"$S\",\"end\":\"$E\",\"rc\":$RC}" > $D/status.json
