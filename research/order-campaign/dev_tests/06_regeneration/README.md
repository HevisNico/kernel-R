# Test 6: regeneration of a machine's records

**Purpose.** Run `regen_machine.py` (`PREDICTION.md` §10) on a fresh clone at the test draw commit, against the
records of test 5's machine `KT`: recalibrate its first eligible circuit and replay its lowest counted tie and late
loser; the results must equal the published ones.

**Result** (`regen_KT.json`, `regen_attempt1.out`).
- The two replayed runs (late loser n = 1, tie n = 3) are byte-identical to the published `n.verify` and `n.truth`.
- The recomputed `race.json` is byte-identical.
- The recomputed `CALIB.json` differed from the published one, for two reasons:
  - the published one came from an older code version (no frozen probe counts, no search-end entries);
  - **a real defect**: the A and B searches run in parallel threads, so their log entries interleave in a varying
    order (same entries, different order). Left as it was, the campaign's regeneration would have failed at random.
    Fixed: the log is sorted by search (stable) before `CALIB.json` is written.
- A regeneration-side defect was fixed too (its log now goes to `regen/Knn.txt`); the same command then resumed,
  pushed its record once, and `check_campaign.py` removed `KT` for "regeneration failed", as it should here.

**Reproducibility of stage D with the final code.** 61001 was calibrated once more with the final code
(`calib_final_code/`) and compared with the regeneration's calibration (`calib_by_regeneration/`, its log sorted the
same way): `CALIB.json` identical except the field `seconds`, `race.json` byte-identical.
