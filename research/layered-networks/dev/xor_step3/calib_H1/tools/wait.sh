#!/bin/bash
end=$(( $(date +%s)+560 )); until [ $(date +%s) -ge $end ] || grep -q 'batch end' /home/user/h1_s3/calib_H1/BATCH.log; do sleep 20; done
echo "$(date -u +%T) uptime -s=$(uptime -s)"; grep -E 'chain|batch end' /home/user/h1_s3/calib_H1/BATCH.log | tail -n +2
for f in /home/user/h1_s3/calib_H1/XOR3_*/COMMANDS.log; do echo "$(basename $(dirname $f)): $(grep -E '^END|D start' $f | tr '\n' ' ') | $(tail -n1 $(dirname $f)/D.log 2>/dev/null | cut -c1-70)"; done
echo "running stage_d6: $(pgrep -fc 'stage_d6.py run')"
