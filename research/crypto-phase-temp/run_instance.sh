#!/bin/sh
# run_instance.sh SEED OUTROOT [K] [JOBS]   one XOR3 instance end to end (development only, exploratory):
#   noiseless calibrations at 0, 27 and 60 C, then K (default 10) noisy calibrations at 27 C with the noise seeds
#   100*SEED + j, j = 1..K (FAKEPID; j = 11..16 are kept for the later noisy runs at 0 and 60 C). At most JOBS
#   (default 4) calibrations at once; a run whose OUTROOT/runs/NAME/start exists is skipped (resume). Then analyze.py.
#   Never the seeds 56047, 84439, 91132 (campaign v7).
set -e
SEED=$1; O=$2; K=${3:-10}; J=${4:-4}
case " 56047 84439 91132 " in *" $SEED "*) echo "seed $SEED is reserved for campaign v7" >&2; exit 2 ;; esac
H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O/runs"; O=$(cd "$O" && pwd)
jobs_file=$O/jobs_$SEED.txt; : > "$jobs_file"
for T in 0 27 60; do echo "i${SEED}_T${T}_off $SEED $T" >> "$jobs_file"; done
j=1; while [ $j -le "$K" ]; do
  N=$((100 * SEED + j)); echo "i${SEED}_T27_n$N $SEED 27 noise_seed=$N" >> "$jobs_file"; j=$((j + 1)); done
while read -r name seed temp ns; do
  [ -e "$O/runs/$name/start" ] && continue
  while [ "$(pgrep -fc "$H/tcal.py")" -ge "$J" ]; do sleep 30; done
  nohup "$H/run1.sh" "$O" "$name" "$seed" "$temp" $ns > /dev/null 2>&1 &
  sleep 5
done < "$jobs_file"
wait
python3 -B "$H/analyze.py" "$O/runs"
