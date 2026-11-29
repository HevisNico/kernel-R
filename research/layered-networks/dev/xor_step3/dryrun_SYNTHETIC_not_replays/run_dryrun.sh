#!/bin/sh
# XOR step 3 DRY RUN on FABRICATED observations (not replays). Run from xor_step3/dryrun_SYNTHETIC_not_replays/.
# Rebuilds each scenario's fabricated inputs in a scratch directory, checks they equal the committed ones, runs
# analyze_step3.py on the committed ones, then compares with the hand-written EXPECTED files.
set -e
TMP=$(mktemp -d)
for S in S1_planted S2_widened_error_only S3_zone_error_43683_only S4_unverified_outside_zone \
         S5_missing_zone_reading_only S6_all_zone_s_observed_F; do
  python3 -I make_fabricated.py ../PREDICTION_STEP3.json "$TMP/$S" "$S" > /dev/null
  diff -r "$TMP/$S/FABRICATED_replays" "$S/FABRICATED_replays"
  cmp "$TMP/$S/FABRICATED_OBSERVATIONS.json" "$S/FABRICATED_OBSERVATIONS.json"
  (cd "$S/FABRICATED_replays" && sha256sum *.json) > "$S/FABRICATED_replays_SHA256SUMS.txt"
  (cd "$S" && python3 -I ../../analyze_step3.py ../../PREDICTION_STEP3.json ACTUAL_RESULTS_FABRICATED.json \
      FABRICATED_replays/*.json > ACTUAL_STDOUT_FABRICATED.txt)
  echo "== $S"
  python3 -I check_dryrun.py "$S/ACTUAL_RESULTS_FABRICATED.json" "$S"/EXPECTED*.json > "$S/CHECK.txt" || { cat "$S/CHECK.txt"; exit 1; }
  cat "$S/CHECK.txt"
done
rm -rf "$TMP"
