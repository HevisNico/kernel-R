#!/bin/bash
# XOR step 3, H2's seed 88401 replayed on H3: 27 runs of JOBS.txt, at most 4 at a time, each through one.sh.
R=/home/user/xor3r_H3/from_H2_XOR3_88401
echo "runner pid $$ start $(date -u +%FT%TZ) hostname $(hostname) uptime -s $(uptime -s)"
xargs -P4 -L1 $R/one.sh < $R/JOBS.txt
echo "ALL DONE $(date -u +%FT%TZ) hostname $(hostname) uptime -s $(uptime -s)"
date -u +%FT%TZ > $R/ALL_DONE
