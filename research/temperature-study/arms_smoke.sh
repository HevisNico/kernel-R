#!/bin/sh
# Smoke test (not a result): arms A, B, C on one instance at one temperature. Usage: arms_smoke.sh CFG WORK TEMP PRESET27
set -u
CFG=$1; W=$2; T=$3; P27=$4; H=$(dirname "$0"); O=$W/T$T/inst
mkdir -p $O
# arm B: read-only probe from the 27 C preset, then one correction step at T, then the corrected read-only run
python3 -B $H/tchain.py readonly $CFG $O $T preset=$P27 name=B_probe
python3 -B $H/transfer.py correct $P27 $O/B_probe $O/preset_T${T}_corrected.json
python3 -B $H/tchain.py readonly $CFG $O $T preset=$O/preset_T${T}_corrected.json name=B
# arm C: learning on (the v6 training calendar, controls4 stagen round 0) from the corrected preset
python3 -B $H/tchain.py n0 $CFG $O $T preset=$O/preset_T${T}_corrected.json name=C
# arm A: stage D and prediction at T, then the noiseless training at T
python3 -B $H/tchain.py chain $CFG $O $T
python3 -B $H/tchain.py n0 $CFG $O $T name=N0
echo ALLDONE
