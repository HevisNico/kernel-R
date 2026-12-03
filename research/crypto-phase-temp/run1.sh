#!/bin/sh
# run1.sh OUTROOT NAME SEED TEMP [noise_seed=N]   one calibration -> OUTROOT/runs/NAME (start, log.txt, exit, end,
# CALIB_TERMINAL.json, TEMP_CHECK.json; noiseless runs also MISMATCH_CHECK.json). Development only.
H=$(cd "$(dirname "$0")" && pwd); O=$(cd "$1" && pwd); D=$O/runs/$2; mkdir -p "$D"
export PT_BUILD=${PT_BUILD:-$O/build}
cd "$H/../layered-networks"
date -u +%FT%TZ > "$D/start"
python3 -B "$H/tcal.py" specs/xor3.json "$3" "$D" "$4" $5 > "$D/log.txt" 2>&1
echo $? > "$D/exit"
case "$5" in
  noise_seed=*) ;;
  *) python3 -B "$H/mmcheck.py" "$4" "$3" "$D/MISMATCH_CHECK.json" > "$D/mmcheck.log" 2>&1 ;;
esac
date -u +%FT%TZ > "$D/end"
