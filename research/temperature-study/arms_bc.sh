#!/bin/sh
# Arms B and C at one temperature, both transfer variants (development, smoke). Usage:
#   arms_bc.sh CFG OUT TEMP PRESET27 REF27_READONLY_DIR [PASSES]
# PASSES: read-only passes of the final B runs (default 1); the probe always reads once.
# (i) conserved charge on the floating node `sum` (the main transfer); (ii) u fixed. Both reached through the preset
# plus one correction step measured by a read-only probe at TEMP.
set -u
CFG=$1; O=$2; T=$3; P27=$4; REF=$5; PASSES=${6:-1}; H=$(dirname "$0")
mkdir -p $O
python3 -B $H/tchain.py readonly $CFG $O $T preset=$P27 name=B_probe
python3 -B $H/transfer.py correct $P27 $O/B_probe $O/preset_ii.json target=u
python3 -B $H/transfer.py correct $P27 $O/B_probe $O/preset_i.json target=charge ref=$REF
for v in i ii; do
  python3 -B $H/tchain.py readonly $CFG $O $T preset=$O/preset_$v.json name=B_$v passes=$PASSES
  python3 -B $H/tchain.py n0 $CFG $O $T preset=$O/preset_$v.json name=C_$v
done
python3 -B $H/transfer.py qcheck $O/B_i $REF > $O/QCHECK_i.json
python3 -B $H/transfer.py qcheck $O/B_ii $REF > $O/QCHECK_ii.json
echo ALLDONE
