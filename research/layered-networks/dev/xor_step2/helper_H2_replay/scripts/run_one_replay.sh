#!/bin/bash
# One grid_replay3.py run (08c0258b, sha256 45edfa73...) on the freeze 5d02acce. Args: GROUP SEED MEAN SEP O10 O11
set -u
G=$1; SEED=$2; MEAN=$3; SEP=$4; O0=$5; O1=$6
W=/home/user/xor_step2_H2
INST=$W/inst_pushed/research/layered-networks/dev/xor_step2/$G/XOR3_$SEED
NAME=XOR3_${SEED}_m${MEAN}_s${SEP}_c10${O0}_c11${O1}
OUT=$W/replays/${G}_replay/$NAME
mkdir -p $OUT
ARGV=(/opt/layered-venv/bin/python -B $W/seal/grid_replay3.py /home/user/dev $INST $MEAN $SEP $O0 $O1 $OUT)
START=$(date -u +%FT%TZ)
cd $W/replays
"${ARGV[@]}" > $OUT.log 2>&1
RC=$?
END=$(date -u +%FT%TZ)
RAW=$( [ -f $OUT/replay.raw ] && sha256sum $OUT/replay.raw | cut -d' ' -f1 || echo none)
RSZ=$( [ -f $OUT/replay.raw ] && stat -c %s $OUT/replay.raw || echo 0)
python3 -I - "$OUT" "$NAME" "$START" "$END" "$RC" "$RAW" "$RSZ" "${ARGV[@]}" <<'PY'
import json, sys
out, name, st, en, rc, raw, rsz, *argv = sys.argv[1:]
try:
    r = json.load(open(out + "/replay.json")); di, status, tm = r["deck_identical"], r["status"], r["times_us"]
except Exception as e:
    di, status, tm = None, f"no replay.json ({e!r})", None
json.dump(dict(run=name, argv=argv, start_utc=st, end_utc=en, rc=int(rc), status=status, deck_identical=di, times_us=tm,
               replay_raw_sha256=raw, replay_raw_bytes=int(rsz)), open(out + ".run.json", "w"), indent=1)
PY
echo "$NAME rc=$RC"
