#!/bin/bash
# at most two chains at a time: s1,s2 together; s3 takes the first free slot, s4 the next
S=/tmp/claude-0/-home-user-kernel-R/0f03f751-a370-5164-bc07-0401725b602c/scratchpad/s3; Q=/home/user/h5_step3/calib_H5/SCHEDULE.log
go() { echo "launch $1 $(date -u +%FT%TZ)" >> $Q; $S/chain.sh $1; echo "chain_exit $1 rc=$? $(date -u +%FT%TZ)" >> $Q; }
echo "uptime_s $(uptime -s) scheduler start $(date -u +%FT%TZ)" > $Q
go 96594 & go 52554 &
wait -n; go 84377 &
wait -n; go 75187 &
wait; echo "ALL_CHAINS_ENDED $(date -u +%FT%TZ)" >> $Q
