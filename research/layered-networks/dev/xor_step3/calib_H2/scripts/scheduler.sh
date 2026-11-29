#!/bin/bash
# XOR step 3, helper H2: at most TWO chains at a time. s1 and s2 start together; s3 takes the first free slot, s4 the next.
# If a chain ends in "interruption", nothing else is launched (coordinator's brief, point 6).
set -u
S=/home/user/xor_step3_H2/scripts; OUT=/home/user/xor_step3_H2/calib_H2; LOG=$OUT/SCHEDULER.log
SEEDS=(79439 66072 97683 88401)
Q=$(date +%s)
echo "$(date -u +%FT%TZ) scheduler start, pid $$, uptime -s $(uptime -s), seeds ${SEEDS[*]}" >> $LOG
declare -A PIDSEED; next=0; stop=0
launch() { local s=${SEEDS[$next]}; setsid $S/chain.sh $s $Q > $OUT/chain_$s.nohup 2>&1 < /dev/null & PIDSEED[$!]=$s; echo "$(date -u +%FT%TZ) launched chain $s pid $!" >> $LOG; next=$((next+1)); }
launch; launch
while [ ${#PIDSEED[@]} -gt 0 ]; do
  wait -n -p done_pid; rc=$?
  s=${PIDSEED[$done_pid]}; unset "PIDSEED[$done_pid]"
  o=$(cat $OUT/XOR3_$s/OUTCOME 2>/dev/null || echo "none (no OUTCOME written: chain process ended without the wrapper, treated as interruption)")
  echo "$(date -u +%FT%TZ) chain $s ended (wait rc $rc): outcome $o" >> $LOG
  case "$o" in done|timeout|seed-specific-failure) ;; *) stop=1; echo "$(date -u +%FT%TZ) STOP: interruption on $s, nothing else is launched" >> $LOG ;; esac
  if [ $stop -eq 0 ] && [ $next -lt ${#SEEDS[@]} ]; then launch; fi
done
echo "$(date -u +%FT%TZ) scheduler end; not launched: ${SEEDS[*]:$next}" >> $LOG
