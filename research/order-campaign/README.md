# Race-order campaign: R keeps the order

A confirmatory campaign, in the style of campaign v6, on the result found in PR 211 (exploration): when two
learning cells A and B race and a record cell R takes part in stopping the race, R's ports still give the order of
arrival after a holder has made the loser write late, so that A and B can no longer be told apart by their state.

**Status: development record.** Two freezes and two rehearsals were made from this folder; the second rehearsal
ran clean as a procedure but one counted run was misclassified (read-level margin of A/B, not of R), so by the stop
rule no campaign was run from it (`dev_tests/09_second_rehearsal`). An analysis of R itself on that data
(`dev_tests/10_r_only_analysis`, after the fact) found R right in every run with large margins; since the result is
largely structural in this design, the campaign was stopped here (`DEV_NOTES.md`, "Closing"). The draft preregistration is
[`PREDICTION.md`](PREDICTION.md); the development log is [`DEV_NOTES.md`](DEV_NOTES.md); the tests made so far are in
[`dev_tests/`](dev_tests/).

## How the campaign runs

1. **Freeze.** The code and the text of `PREDICTION.md` are frozen; their SHA-256 are recorded
   (`check_campaign.py manifest`).
2. **Rehearsal.** 15 seeds drawn after the freeze commit, one per machine on 15 machines, run exactly as the campaign. It tests the
   procedure; any failure stops everything and forces a new freeze (`PREDICTION.md` §11).
3. **Publication.** `PREDICTION.md` and the exclusion list are pushed alone; the hash of that commit gives the 45
   campaign seeds (`draw_seeds.py`), published in the next commit (the draw commit).
4. **Machines** (15, about 3 h each). Each machine session follows `MACHINE_PROMPT.md` and runs
   `run_machine.py Knn DRAW_<LABEL>.json`: machine check, noiseless calibration of its 3 circuits, calibration record,
   barrier, 9 noisy runs per eligible circuit, run record. Each pushes only to its own branch
   `research/order-campaign-<label>-<P8>-Knn`.
5. **Cutoff** (`cutoff.py`): the state of every machine's branch is fixed in a commit; later pushes are ignored.
6. **Regeneration** (15 fresh sessions, about 1 h): `regen_machine.py Knn` recalibrates one circuit and replays two
   runs of each machine, which must be identical.
7. **Checks and analysis**, on a machine that ran nothing: `check_campaign.py check` (draw, frozen files, records,
   regeneration; a failed check removes that machine's circuits), then `analyze_campaign.py` (classification first,
   then the reference traces; the verdicts).

## Verdicts (`PREDICTION.md` §7)

- **Main claim**: REFUTED by any misclassified counted run (or a run naming the wrong winner); otherwise CONFIRMED if
  at least 20 circuits have both a counted tie and a counted late loser, there are at least 60 counted ties and 80
  counted late losers, at most 5 % of runs are not completed and no procedure anomaly; otherwise NOT REACHED.
- **Control** (one run without holder per circuit): REFUTED by any false accusation of late writing.

## Files

| File | Role |
|---|---|
| `PREDICTION.md` | the draft preregistration |
| `ordeck.py` | builds the A–B–R deck (SKY130 cells, sealed write gate, read levels) |
| `ordrive.py` | runs one race: race, holder phase, sealed verify reads; prints VERIFY (verifier's input) and TRUTH (reference trace) |
| `shim.c` | getpid shim: seeds each run's noise (FAKEPID) and logs the value received |
| `verify_blind.py` | the frozen blind verifier (from the exploration, unchanged; `classify` only) |
| `calib_order.py` | stage D: automatic noiseless calibration of one circuit |
| `run_instance.py` | the 9 noisy runs of one circuit (barrier, atomic files, resumable) |
| `machine_check.py` | blocking check of a machine (pins, shim, reference replay) |
| `run_machine.py` | one machine's whole share, resumable |
| `regen_machine.py` | regeneration of one machine's records |
| `check_campaign.py` | frozen-file manifest; the §10 checks |
| `cutoff.py` | the end of the machines' phase, fixed in a commit |
| `analyze_campaign.py` | the only script that computes verdicts |
| `draw_seeds.py` | exclusion list and seed draw |
| `MACHINE_PROMPT.md` | the instructions given to machine and regeneration sessions |
| `reference/` | the reference noisy run (seed 56047, FAKEPID 5604799) and its configuration |
| `DEV_NOTES.md` | development log: every rule change and its reason |
| `dev_tests/` | one folder per development test, each with its own README |

## Development tests (`dev_tests/`)

| Folder | What it checks | Outcome |
|---|---|---|
| `01_calibration_56047` | automatic calibration against the exploration's hand calibration | same values within 5 µV |
| `02_calibration_61001_61003` | calibration on two other circuits | both eligible |
| `03_transition_zone_61001` | a non-monotonic boundary, and its diagnostic | rule adopted for small zones |
| `04_local_machine_test` | one machine end to end, on a local copy | two gaps fixed; 9/9 runs correct |
| `05_forced_failures` | refused push, two copies, lost work tree, interrupted write | all handled; runs reproducible |
| `06_regeneration` | the regeneration of a machine's records | runs identical; a log-order defect fixed |
| `07_local_dress_rehearsal` | the whole procedure at the smallest scale (freeze, draw, machine, new host, cutoff, regeneration, checks, analysis) | passes; two defects fixed (exclusion list, sync order) |
| `08_window_and_rounds` | stage D with R's window check and the race-boundary rounds (final code) | 53315 and 74326 eligible, 76805 not; CALIB reproducible |
| `09_second_rehearsal` | the full rehearsal under the second freeze, 15 machines | procedure clean; 1 of 103 counted runs misclassified (level-2 margin): stop rule |
| `10_r_only_analysis` | R alone on the second rehearsal's data (after the fact) | order from R correct in all runs; R margins about 0.5 dose; mark stable; A/B doses identical |

## Durations (measured)

Calibration of one circuit about 40 to 45 min on 4 cores (with the race-boundary rounds and R's window); one noisy
run about 5 min; the 9 runs of a circuit about 12 min (4 in parallel). One machine with 3 circuits: about 3 h.
