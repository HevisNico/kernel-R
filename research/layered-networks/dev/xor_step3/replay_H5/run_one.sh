#!/bin/bash
# one grid_replay3.py run (step 3, H5); argv: SEED MEAN SEP O10 O11. Writes END <case> rc=<rc> wall_s=<s> and UTC start/end.
Y=/tmp/claude-0/-home-user-kernel-R/0f03f751-a370-5164-bc07-0401725b602c/scratchpad/s3r; O=/home/user/h5_step3r/replay_H5
S=$1; M=$2; P=$3; A=$4; B=$5; N=XOR3_${S}_m${M}_s${P}_c10${A}_c11${B}; D=$O/runs/$N; mkdir -p $D
export PATH=$HOME/.elan/bin:$PATH
ARGV=(/opt/layered-venv/bin/python -B $Y/pub/grid_replay3.py /home/user/freeze $Y/inst/XOR3_$S $M $P $A $B $D)
printf '%q ' "${ARGV[@]}" > $D/ARGV.txt; echo >> $D/ARGV.txt
st=$(date -u +%FT%TZ); t0=$(date +%s); (cd $D && "${ARGV[@]}") > $D/run.log 2>&1; rc=$?; w=$(( $(date +%s)-t0 )); en=$(date -u +%FT%TZ)
echo "{\"run\":\"$N\",\"start\":\"$st\",\"end\":\"$en\",\"rc\":$rc,\"wall_s\":$w,\"uptime_s\":\"$(uptime -s)\"}" > $D/RUN_META.json
echo "END $N rc=$rc wall_s=$w start=$st end=$en"
