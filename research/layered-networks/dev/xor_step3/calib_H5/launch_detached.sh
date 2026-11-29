#!/bin/bash
# detached launcher for s3, s4: each starts when fewer than 2 chains run (live chain.sh processes of real chains)
S=/tmp/claude-0/-home-user-kernel-R/0f03f751-a370-5164-bc07-0401725b602c/scratchpad/s3; Q=/home/user/h5_step3/calib_H5/SCHEDULE_DETACHED.log
export H5_DETACHED=1
echo "launcher start $(date -u +%FT%TZ) pid $$ sid $(ps -o sid= -p $$) uptime_s $(uptime -s)" >> $Q
running() { pgrep -f "$S/chain.sh (96594|52554|84377|75187)\$" | wc -l; }
for seed in 84377 75187; do
  while [ "$(running)" -ge 2 ]; do sleep 15; done
  echo "launch $seed $(date -u +%FT%TZ) (running before: $(running))" >> $Q
  setsid nohup $S/chain.sh $seed > /dev/null 2>&1 < /dev/null &
  echo "  pid $! " >> $Q; sleep 5
done
echo "launcher end $(date -u +%FT%TZ)" >> $Q
