#!/bin/bash
# calib.sh "x p amp vinit dvf" ... : runs each in parallel (4 at a time). Written by worker 1.
for j in "$@"; do set -- $j; echo "$1 $2 $3 $4 $5"; done | xargs -P 4 -L 1 sh -c 'python3 ordrive.py calib "c_$0_$1_$2_$3_$4" $0 $1 $2 $3 $4 | grep CALIB'
