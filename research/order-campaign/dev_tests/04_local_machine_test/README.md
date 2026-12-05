# Test 4: one machine's whole sequence, on a local copy

**Purpose.** Run `run_machine.py` end to end (machine check, stage D, calibration record, barrier, 9 noisy runs, run
record) without touching GitHub: a local copy of the repository whose `origin` is a local bare repository. Machine
`KT`, seed 61001 (already calibrated, so stage D is skipped), label `test`.

**Gaps found and fixed.**
- `attempt1_identity_gap.out`: the owner identity is looked up in `origin/main`; the copy's stale local `main` did not
  have it. (On a real session `origin/main` is GitHub's.)
- `.gitignore` ignores `*.log`, so the machine log could not be committed: it is now `machine_log/Knn.txt`.

**Result** (`attempt2.out`, `machine_log_KT.txt`): machine check passed (reference replay byte-identical), both records
pushed under the owner's name, 9 runs in 12 min 19 s, resume skipping the finished steps. Analysis of the 9 runs
(`runs_61001/`): 8 owner runs counted (3 ties, 5 late losers), all classified correctly; the control (a tie) correct.
These runs use the TRUTH format before `vstore` was added.
