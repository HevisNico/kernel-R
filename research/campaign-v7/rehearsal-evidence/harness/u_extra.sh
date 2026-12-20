#!/bin/bash
# Paths are neutral: set REPO (the repository checkout), OUTROOT (the rehearsal OUTROOT), SCRATCH (the folder of the scratch OUTROOTs), NOISE_TREE (the noise tree at the plan's noise_commit) and, for the shell scripts, PY (the pinned interpreter).
# scratch harness (published with the rehearsal evidence): control U on a non-designated arm/seed, as cmd_u runs it, into $SCRATCH/scratch-u
arm=$1; seed=$2; d=$SCRATCH/scratch-u/U_${arm}_${seed}; mkdir -p $d
cp $OUTROOT/XOR3_${seed}/calib/PLAN.json $d/PLAN.json
cd $NOISE_TREE/research/layered-networks
s=$(date +%s)
$PY -B $REPO/research/campaign-v7/arms.py untrained $arm $d/PLAN.json $NOISE_TREE $REPO/research/layered-networks/specs/xor3.json $d/U $seed seal_log=a0beee948a8780172d0c7b9d87c8e79c7791bfcb seal_branch=evidence/campaign-v7-rehearsal-records-K01 overlay=config_inverter_c5.json > $d/U.log 2>&1
echo "exit $? wall_s $(( $(date +%s) - s ))" > $d/done
