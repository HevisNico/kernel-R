#!/bin/bash
# one grid_replay3.py run: SEED MEAN SEP ORDER_c1_0 ORDER_c1_1
R=/home/user/xor3r_H3/from_H2_XOR3_88401; SEED=$1; M=$2; SP=$3; A=$4; B=$5
CASE=XOR3_${SEED}_m${M}_s${SP}_c10${A}_c11${B}; O=$R/runs/$CASE; mkdir -p $O
ARGV="/opt/layered-venv/bin/python -B $R/grid_replay3.py /home/user/dev $R/inst/XOR3_$SEED $M $SP $A $B $O/out"
t0=$(date -u +%FT%TZ); s0=$(date +%s)
(cd $O && PATH=$HOME/.elan/bin:$PATH $ARGV > $O/run.log 2>&1); rc=$?
t1=$(date -u +%FT%TZ); w=$(( $(date +%s)-s0 ))
echo "{\"case\":\"$CASE\",\"seed\":$SEED,\"argv\":\"$ARGV\",\"start\":\"$t0\",\"end\":\"$t1\",\"wall_s\":$w,\"rc\":$rc}" > $O/RUN.json
echo "END $CASE rc=$rc wall_s=$w start=$t0 end=$t1"
