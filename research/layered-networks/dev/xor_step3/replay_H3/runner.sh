#!/bin/bash
# XOR step 3 replays, helper H3: 108 runs of JOBS.txt, at most 4 at a time, each through one.sh.
R=/home/user/xor3r_H3
echo "runner pid $$ started $(date -u +%FT%TZ), uptime -s $(uptime -s); waiting for PROOF_DONE"
for i in $(seq 1 120); do [ -f $R/PROOF_DONE ] && break; sleep 1; done
[ -f $R/PROOF_DONE ] || { echo "no PROOF_DONE after 120 s: nothing run"; exit 1; }
echo "runs start $(date -u +%FT%TZ)"
xargs -P4 -L1 $R/one.sh < $R/JOBS.txt
echo "ALL DONE $(date -u +%FT%TZ)"
date -u +%FT%TZ > $R/ALL_DONE
