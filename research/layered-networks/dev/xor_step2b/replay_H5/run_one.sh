#!/bin/bash
# one grid_replay3.py run; argv: SEED MEAN SEP O10 O11
X=/tmp/claude-0/-home-user-kernel-R/0f03f751-a370-5164-bc07-0401725b602c/scratchpad/rep; OUT=/home/user/h5_replay2b
S=$1; M=$2; P=$3; A=$4; B=$5; N=XOR3_${S}_m${M}_s${P}_c10${A}_c11${B}; D=$OUT/$N; mkdir -p $D
export PATH=$HOME/.elan/bin:$PATH
ARGV=(/opt/layered-venv/bin/python -B $X/pub/grid_replay3.py /home/user/freeze $X/inst/XOR3_$S $M $P $A $B $D)
printf '%q ' "${ARGV[@]}" > $D/ARGV.txt; echo >> $D/ARGV.txt
st=$(date -u +%FT%TZ); (cd $D && "${ARGV[@]}") > $D/run.log 2>&1; rc=$?; en=$(date -u +%FT%TZ)
echo "{\"run\":\"$N\",\"start\":\"$st\",\"end\":\"$en\",\"rc\":$rc}" > $D/RUN_META.json; echo "$N rc=$rc $st $en"
