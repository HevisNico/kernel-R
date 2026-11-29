#!/bin/bash
L=/home/user/h1_s3r/runner.log; end=$(( $(date +%s)+560 ))
until [ $(date +%s) -ge $end ] || grep -q 'runner end' $L; do sleep 20; done
n=$(grep -c '^END ' $L); bad=$(grep '^END ' $L | grep -vc ' rc=0 ' || true)
echo "$(date -u +%T) uptime -s=$(uptime -s) END=$n/108 nonzero=$bad runner_alive=$(pgrep -fc 'h1_s3r/tools/runner.sh') $(grep -E 'runner end|SKIP' $L | tr '\n' ' ')"
