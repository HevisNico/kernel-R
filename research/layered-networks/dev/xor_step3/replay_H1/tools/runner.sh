#!/bin/bash
# H1 step-3 replays: all 108 runs, at most 4 at a time, each through one_run.sh. Waits for GO before any work.
B=/home/user/h1_s3r
echo "runner pid $$ started $(date -u +%FT%T.%3NZ) uptime -s $(uptime -s); waiting for $B/GO"
until [ -e $B/GO ]; do sleep 2; done
echo "GO seen $(date -u +%FT%T.%3NZ)"
seq 0 107 | xargs -P 4 -I{} $B/tools/one_run.sh {}
echo "runner end $(date -u +%FT%T.%3NZ) xargs rc=$?"
