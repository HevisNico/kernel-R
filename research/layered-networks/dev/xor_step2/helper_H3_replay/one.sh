#!/bin/bash
# one grid_replay3.py run: SEED MEAN SEP O10 O11
R=/home/user/xor2_H3_replay; SEED=$1; M=$2; SP=$3; A=$4; B=$5
NAME=XOR3_${SEED}_m${M}_s${SP}_c10${A}_c11${B}; O=$R/runs/$NAME; mkdir -p $O
ARGV="/opt/layered-venv/bin/python -B $R/grid_replay3.py /home/user/dev $R/inst/XOR3_$SEED $M $SP $A $B $O/out"
t0=$(date -u +%FT%TZ); s0=$(date +%s)
(cd $O && PATH=$HOME/.elan/bin:$PATH $ARGV > $O/run.log 2>&1); rc=$?
t1=$(date -u +%FT%TZ)
echo "{\"name\":\"$NAME\",\"seed\":$SEED,\"argv\":\"$ARGV\",\"start\":\"$t0\",\"end\":\"$t1\",\"wall_s\":$(( $(date +%s)-s0 )),\"rc\":$rc}" > $O/RUN.json
