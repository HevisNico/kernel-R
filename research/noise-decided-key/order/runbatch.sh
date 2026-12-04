#!/bin/bash
# runbatch.sh FIRST LAST [cores]: noisy runs J = FIRST..LAST of the race-order test with order.json, 'cores' at a time.
# Each run writes out/ord_rNNN.out (its VERIFY and TRUTH lines). Resumable: a run whose .out holds a VERIFY line is skipped.
# At the end: out/VERIFY.txt (VERIFY lines only, for the blind verifier) and out/TRUTH.txt (kept apart).
cd "$(dirname "$0")"; mkdir -p out
# compile the getpid shim once, before the parallel runs (fix after the 4 December batch, where two runs read a
# half-written shim; see RESULTS_ORDER.md). This version was not used for that batch.
python3 -c "import ordrive; ordrive.shim()"
seq "$1" "$2" | xargs -P "${3:-4}" -I{} sh -c 'n=$(printf "ord_r%03d" {}); grep -q "^VERIFY" out/$n.out 2>/dev/null || python3 ordrive.py run $n order.json fakepid={} > out/$n.out 2> out/$n.err'
grep -h "^VERIFY" out/ord_r*.out > out/VERIFY.txt; grep -h "^TRUTH" out/ord_r*.out > out/TRUTH.txt
echo "runs with a VERIFY line: $(wc -l < out/VERIFY.txt)"
