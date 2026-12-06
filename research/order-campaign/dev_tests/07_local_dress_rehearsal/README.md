# Test 7: local dress rehearsal of the whole procedure

**Purpose.** Run the procedure of `PREDICTION.md` §8–§10 end to end, at the smallest scale, on a local copy whose
`origin` is a local bare repository (nothing pushed to GitHub): label `test`, one machine, one seed drawn for real.
`check_campaign.py` knows the label `test` (1 seed, 1 machine) for this purpose only.

**Line of commits** (`test_commits.txt`): freeze code, then `FREEZE.json` (F); publishing commit adding only
`EXCLUDED_TEST.json` (P); draw commit adding only `DRAW_TEST.json` (D, seed 53315); later the cutoff commit adding only
`CUTOFF_TEST.json` (C) on `research/order-campaign-test-cutoff`.

**Steps and results.**
1. **Exclusion list.** A serious defect showed at once: run from `research/order-campaign/`, `draw_seeds.py excluded`
   listed no JSON file (a path relative to the current folder) and excluded only the 3 development seeds. Fixed;
   the rebuilt line excludes 38 585 seeds.
2. **Machine K01** (`machine_attempt1_killed.out`): machine check passed, stage D of 53315 (eligible, 1720 s),
   calibration record pushed; killed during its runs.
3. **New host**: the work tree was moved away and a fresh clone at D ran the same command.
   `machine_attempt2_sync_defect.out`: a second defect, the first log line was written before the sync and blocked
   the fast-forward (the calibration record now carries the log). Fixed (sync first). `machine_attempt3_new_host.out`:
   synced to the record, machine check run again on the new host (passed), calibration restored (not recomputed),
   9 runs, run record pushed (`machine_log_K01.txt`).
4. **Cutoff** (`CUTOFF_TEST.json`): the tip of K01's branch fixed in a commit.
5. **Regeneration** on a fresh clone (`regeneration.out`, `regen_K01.json`): stage D of 53315 recomputed, CALIB.json
   identical except "seconds", race.json identical; the counted late loser (n = 1) and tie (n = 2) replayed
   byte-identical. Passed.
6. **Checks and analysis** on a fresh clone (`ROOT_analysis/`): every global check passes with its inputs read from
   git (freeze manifest and text hash, the structure of P, D and C, the exclusion list and the draw rebuilt), no
   machine removed; analysis: 8 owner runs counted (4 ties, 4 late losers) and the control (a single winner, WIN_A),
   all correct; largest vstore change during the verify reads 0.96 µV.

The machine in step 3 ran the fixed `run_machine.py`, which was not in this test's freeze; the checks compare the
committed files, which were the test freeze's.
