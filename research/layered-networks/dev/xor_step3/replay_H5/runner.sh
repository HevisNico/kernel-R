#!/bin/bash
# H5 step-3 replay runner: 108 runs of runs.txt, at most 4 at a time, each through run_one.sh. Launched detached
# (setsid nohup). Waits for the GO file so the ps proof is recorded before any run starts.
O=/home/user/h5_step3r/replay_H5; LIST=${1:-$O/runs.txt}
echo "runner pid $$ sid $(ps -o sid= -p $$ | tr -d ' ') pgid $(ps -o pgid= -p $$ | tr -d ' ') started $(date -u +%FT%TZ) uptime_s $(uptime -s) list $LIST"
while [ ! -e $O/GO ]; do sleep 2; done
echo "GO seen $(date -u +%FT%TZ)"
xargs -P 4 -L 1 $O/run_one.sh < $LIST
echo "RUNNER_DONE $(date -u +%FT%TZ)"
