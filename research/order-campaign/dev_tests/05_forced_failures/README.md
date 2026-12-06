# Test 5: forced failures (the second audit's four scenarios)

Local copy with a local bare `origin` (nothing pushed to GitHub), machine `KT`, seed 61001, label `test`.

1. **Push refused** (`scenario_s1.out`): a hook on the local origin refuses every push. The calibration record commit is
   made locally, the five pushes fail, the machine stops with a clear message. After removing the hook, the same
   command pushes **the same commit** (no second commit) (`scenario_s2.out`).
2. **Two copies** (`scenario_s3.out`): a second copy started while the first runs exits at once.
3. **Work tree lost**: the machine is killed during its runs and its work tree deleted; a fresh clone at the draw
   commit runs the same command (`scenario_s4.out`, `machine_log_KT_after_wipe.txt`). It syncs to its published
   calibration record: machine check and calibration restored, nothing recomputed; the barrier passes; the runs
   restart.
4. **Interrupted write**: a half-written temporary file placed in the runs folder is removed and logged before the run
   record.

**Result.** All four behave as intended. The 9 runs (`runs_61001/`, TRUTH with `vstore`) are byte-identical (VERIFY)
to those of test 4, made an hour earlier. Analysis (`RESULTS_analysis.json`): 8 owner runs counted (3 ties, 5 late
losers) and the control, all correct; the largest change of `vstore` during the verify reads is 1.04 µV (no write).
