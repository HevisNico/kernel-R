#!/bin/bash
# two chains at a time: s1 and s2 together, then s3 and s4 each take the next free slot.
OUT=/home/user/h1_s3/calib_H1; T=/home/user/h1_s3/tools; LOG=$OUT/BATCH.log
echo "batch start $(date -u +%FT%T.%3NZ) uptime -s $(uptime -s)" >> $LOG
launch() { echo "chain $1 start $(date -u +%FT%T.%3NZ)" >> $LOG; $T/chain.sh $1 $OUT; echo "chain $1 returned rc=$? $(date -u +%FT%T.%3NZ)" >> $LOG; }
launch 51105 & launch 86904 &
wait -n; launch 58325 &
wait -n; launch 96590 &
wait; echo "batch end $(date -u +%FT%T.%3NZ)" >> $LOG
