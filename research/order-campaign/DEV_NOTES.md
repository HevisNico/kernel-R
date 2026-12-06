# Race-order campaign: development notes

Development log of the campaign's code, before the freeze. Nothing here is preregistered.

## Calibration rule for non-monotonic transition zones (5 Dec 2026)

**What happened.** Seed 61001 (a code-check seed, outside any draw), first automatic calibration: the bisection of
R's coincidence boundary (joint read of both ports at amplitude 0.49, noiseless, nominal deck options) went
non-monotonic in its last round. Probes from 0.3867184 to 0.3867248 V, 1.28 uV apart, gave
`F F s s F s` (F: fires, s: silent). The code then in force made the instance ineligible.

**Diagnostic replay** (`diag_monotone.py`: the same probes and their two bounds, nominal options and then tighter
ones, reltol 1e-4 -> 1e-6 and maximum step 200 ns -> 20 ns, substituted in memory; the campaign deck is unchanged):

| options | 0.3867184 | 0.3867197 | 0.3867210 | 0.3867222 | 0.3867235 | 0.3867248 |
|---|---|---|---|---|---|---|
| nominal | F | F | s | s | F | s |
| tight | s | s | s | s | s | s |

With the tight options, a scan from 0.386702 to 0.386724 V in 2 uV steps is monotonic (fires up to 0.386716,
silent from 0.386718): the boundary moves down by about 3 to 6 uV and the inversion is not seen at that spacing.
This indicates sensitivity of the boundary to the numerical settings at the uV scale; the replay alone does not
settle the physical or numerical origin of the zone. Recorded as: transition zone observed, 6.4 uV wide (nominal
options). The campaign keeps the nominal options for every run and every verdict.

**Rule adopted** (Nicolas, before the freeze, applied to every instance with the same code; 61001 and 61003 are
calibrated again with it):
- every probe of every bisection is logged in CALIB.json;
- a transition zone is bounded by its two outer probes that behave as expected; its width is their distance;
- R's coincidence boundary: a zone up to 20 uV is allowed (R sits 1.25 dose, about 1.7 mV, below it); the boundary
  is the zone's midpoint, then the 1.25 dose reserve;
- A and B scans: a zone up to 10 uV is allowed, the boundary is its midpoint; A and B are placed at their open
  boundary + 30 uV, and a noiseless read at that point must be silent;
- For R's read amplitudes, any observed non-monotonicity makes the instance ineligible; a monotonic bracket is
  accepted at the existing amplitude resolution (rule unchanged);
- a wider zone makes the instance ineligible, with that cause; zones are counted per instance and their widths
  reported in the campaign's analysis, as are the fallbacks from the narrow to the wide search interval.

## Changes after the independent audit of the draft prediction (5 Dec 2026)

- Stage D no longer depends on the machine: the probes per bisection round are frozen rules (K_CELL = 2,
  K_JOINT = 4, K_AMP = 2, the values every calibration so far used on 4 cores), recorded in CALIB.json; how each
  search ended is logged. An assertion failure (pinned simulator, models, configuration) stops the machine instead of
  being recorded as a software failure.
- The shim is compiled to work/shim_<hash of shim.c>.so, so a changed shim.c is always compiled again.
- `machine_check.py`: blocking check of each machine (pins, shim, byte-identical replay of the reference noisy run
  `reference/ref56047.out`: seed 56047, FAKEPID 5604799, story B_wins_late_loser, class LATE_B, 281 s alone on 4
  cores). Passed here.
- `run_instance.py`: barrier (fetches the machine's calibration record and requires byte-identical calibration
  files), one atomic file per run and kind (verify, seedcheck, truth, failed), time limit per run; resumable, see
  the launcher section below.
- `analyze_campaign.py`: inventory of the run folders (procedure anomalies), classification before the seed checks,
  seed checks (FAKEPID = 100 S + 60 + n recomputed) before any TRUTH line; refutations that do not need the run to be
  counted (owner run whose holder failed, naming the other winner; a seed-not-applied run with a wrong class; any
  LATE output of the control); CONFIRMED also requires at most 5 % of planned runs not completed and no procedure
  anomaly. Self-tested on synthetic runs (one per scenario).
- `draw_seeds.py`: exclusion list built from an explicit commit (the publishing commit's parent); round-robin split.

## Machine launcher and its end-to-end test (5 Dec 2026)

- `run_machine.py Knn DRAW.json` runs one machine's share (machine check, stage D, calibration record, barrier and
  noisy runs, run record), resumable after an interruption; `MACHINE_PROMPT.md` is the instruction given to each
  machine session. `run_instance.py` resumes too: a run with any file written is never run again, a run with none
  is started (deterministic for its FAKEPID).
- Test on a local copy whose origin is a local bare repository (nothing pushed to GitHub), machine "KT", seed 61001
  (a code-check seed, outside any draw), stage D already done. Two gaps found and fixed: the identity lookup needs
  GitHub's main (the copy's stale local main had no owner commit in its last 60), and `.gitignore` ignores `*.log`
  (the machine log is now `machine_log/Knn.txt`). After the fixes: machine check passed (reference replay
  identical), both records pushed under the owner's name, 9 runs in 12 min 19 s, resume skipping finished steps.
  The analysis on those 9 runs: 8 owner runs counted (3 ties, 5 late losers), all correct; control counted (tie),
  correct; no anomaly.
- Observation: in the noisy runs, the "verify drift" (largest change of a stored voltage between just before the
  verify reads and the end) is 330 to 730 uV, against 0.6 uV in the noiseless checks. Explained: the stored
  voltage vmem is the output of the integrator's amplifier, whose reference input carries the injected noise nzo
  (white, about 270 uV, `research/circuit/cell.spice` lines 60-61), so a single sample of vmem carries that noise.
  Check: the ports that are never read and cannot write (A port 2, B port 2) show changes of the same size and
  random sign (about +-200 to 480 uV) over the same interval in the 9 test runs. It is sampling noise, not a write.
  Settled after the second audit: TRUTH now also records vstore = vmem minus the integrator's summing node (the
  voltage across the integrating capacitor). On the regenerated reference run, during the verify reads, vstore
  changes by 0.23 to 0.93 uV on the six ports while vmem changes by 55 to 533 uV: no write, sampling noise only.
  The analysis reports the vstore change of every noisy run; the reference VERIFY line is unchanged.

## Changes after the second audit (5 Dec 2026)

- Branches carry the label: `research/order-campaign-<label>-Knn` (rehearsal and campaign never share a branch);
  regeneration on `research/order-campaign-<label>-regen-Knn`.
- `run_machine.py`: one copy at a time (flock); sync to the published branch before anything (a published
  calibration is restored, never recomputed); a record commit made but not pushed is pushed again, never made twice;
  interrupted writes (*.tmp) removed and logged before the run record; identity looked up over the whole history of
  origin/main (not written in any file).
- `calib_order.py`: race.json then CALIB.json written atomically; the machine stops only on the pinned-simulator or
  model assertions, any other assertion is a software failure of the instance; `out=DIR` for regeneration.
- `run_instance.py`: temporary names per process; write order verify, seedcheck, truth.
- `ordrive.py`: TRUTH records `vstore` (vmem minus the summing node); reference run regenerated (same VERIFY line).
- `regen_machine.py` (regeneration, one fresh session per machine) and `check_campaign.py` (manifest of frozen
  and shared files; the §10 checks, writing CHECKS.json; per-machine removal); `analyze_campaign.py` reads
  CHECKS.json (abort, removed machines with their refutations kept, causes of non-calibrated instances), reports
  interrupted writes, level-2-only reads and the vstore change, and flags R firing with fewer than two arrivals.
- `MACHINE_PROMPT.md`: background run with polling, check that no copy runs before a restart; regeneration text.
- Fixed in the text: goal wording, time limit 3600 s, machines start from the draw commit, the end of the machines'
  phase (all finished or stopped twice, or 6 h), rehearsal draw and exclusion, split counted from i = 0.

**Local end-to-end test with forced failures** (copy with a local bare origin, nothing pushed to GitHub, machine
KT, seed 61001, label `test`):
1. push refused by a hook: the calibration record commit is kept, the machine stops with a clear message; after
   removing the hook, the same command pushes the same commit (no second commit);
2. a second copy started while the first runs exits at once;
3. machine killed during its runs, work tree deleted, fresh clone at the draw commit: the machine syncs to its
   published calibration record (machine check and calibration restored, nothing recomputed), the barrier passes,
   the runs restart;
4. a half-written temporary file placed in the runs folder: removed and logged before the run record.
The 9 runs are byte-identical (VERIFY) to those of the first local test an hour earlier; the analysis gives 8 owner
runs counted (3 ties, 5 late losers) and the control, all correct; the largest vstore change during the verify reads
is 1.04 uV. `check_campaign.py` on these branches: frozen files, records and machine check pass; the fictitious
test draw aborts as it should.

**Regeneration test** (`regen_machine.py KT` on a fresh clone at the test draw commit): the two replayed runs (the
lowest late loser and the lowest tie) are byte-identical to the published `n.verify` and `n.truth`; the recomputed
`race.json` is byte-identical. The recomputed `CALIB.json` differed, for two reasons: the published one came from an
older code version (no frozen probe counts, no search-end entries), and, a real defect, the A and B searches run in
parallel threads so their log entries interleave in a varying order (same entries, different order). Fixed: the log
is sorted by search (stable) before CALIB.json is written. A regeneration-side defect was also fixed (its log now
goes to `regen/Knn.txt`). After the fixes the regeneration resumed, pushed its record once, and `check_campaign.py`
removed the test machine for "regeneration failed", as it should with that old calibration.

**Stage D reproducibility with the final code.** 61001 calibrated once more with the final code and compared with
the regeneration's calibration (log sorted the same way): CALIB.json identical except "seconds", race.json
byte-identical (`dev_tests/06_regeneration/`).

## Reorganisation (5 Dec 2026)

The development tests are now in `dev_tests/`, one folder per test with its README (the earlier calibrations of
56047, 61001 and 61003 moved there from `calib/`, and `diag_monotone.py` with the transition-zone test). `calib/`
and `runs/` are left for the campaign's own outputs. The reference run's configuration is
`reference/ref56047_race.json` (a byte-identical copy of the 56047 `race.json`). `README.md` describes the folder.
Paths quoted in the sections above are those of the time.

## Changes after the third audit (5 Dec 2026)

- `run_machine.py`: a branch's existence is asked with `git ls-remote --exit-code` (a failure to reach origin stops
  the machine instead of being taken for a missing branch); on every start after the first, the reference replay is
  run again (into `machine_log/Knn.check_<time>.json`, committed with the run record) and must pass, so a new host
  is always checked; the machine log is committed with the calibration record too; the sync comes before the first
  log line (found by the dress rehearsal below: a log line written before the sync blocked the fast-forward); the
  runner's output (DONE, FAILED, barrier restorations) goes to the machine log.
- `run_instance.py`: a local calibration file that differs from the record is restored from it and logged.
- `cutoff.py`: the end of the machines' phase as a commit (tips of every record branch in `CUTOFF_<LABEL>.json`).
- `regen_machine.py`: reads the machine at its cutoff commit; picks only counted runs (noise seed checked); survives
  a time limit or a missing configuration ("not started"); a not-completed run whose replay completes with a
  refuting class is an exposed failure.
- `check_campaign.py`: every input read from git (freeze, publishing, draw and cutoff commits), structural checks of
  those commits, the text hash of PREDICTION.md in the manifest, empty ROOT, machines read at the cutoff; exposed
  failures passed to the analysis, which then does not allow CONFIRMED; a removed machine's anomalies are reported
  only. A machine with a calibration record but no run record is not removed: its runs are not completed.
- File names per label: `EXCLUDED_<LABEL>.json`, `DRAW_<LABEL>.json`, `CUTOFF_<LABEL>.json`; the line of commits on
  `research/order-campaign-freeze` is written in PREDICTION.md §8.
- **A serious defect found by the dress rehearsal:** `draw_seeds.py excluded` listed the JSON files with a path
  relative to the current folder, so run from `research/order-campaign/` it excluded only the 3 development seeds
  instead of about 38 600. Fixed (`git ls-tree --full-tree`); the result is now the same from any folder.

## Changes after the fourth audit (5 Dec 2026)

- `MACHINE_PROMPT.md`: the process checks use the bracket form (`pgrep -f "[r]un_machine.py Knn"`). Checked in this
  session's shell: inside a `bash -c` wrapper the plain form matches the wrapper's own command line and reports a
  process when none runs (it would have kept a dead machine from ever being restarted); the bracket form prints
  nothing when nothing runs and finds a live process.
- `check_campaign.py`: global line check (abort): P descends from F, and the commits from F to P's parent are exactly
  the rehearsals' publishing and draw pairs (none before the first rehearsal, one before rehearsal2, at least one
  before the campaign); a machine whose committed restart checks did not all pass is removed; the label `test` is
  accepted only with `--local-test`.
- `regen_machine.py`: the regeneration host runs the machine check at every start; if it fails, nothing is
  regenerated. Its host check is committed with the regeneration.
- `run_instance.py`: a dead comparison removed from the barrier.
- Tests on the dress rehearsal's line (`dev_tests/07`): the normal case passes; the label `test` without
  `--local-test` aborts; an extra commit between F and P aborts (naming the commit); the label `campaign` with no
  rehearsal before P aborts.

## Changes after the fifth audit (5 Dec 2026)

- A machine is removed only if its last restart check failed; earlier failed restart checks followed by a passed one
  are reported only (a host that fails its check computes nothing).
- Restart checks are committed with the calibration record too.
- Line check: the k-th rehearsal pair must carry the k-th rehearsal's file names (REHEARSAL, then REHEARSAL2).
  Tested: a pair EXCLUDED_REHEARSAL / DRAW_REHEARSAL2 aborts, the right pair passes, a rehearsal label with a pair
  before it aborts; the dress rehearsal's normal case still passes.
- PREDICTION.md: end of the regeneration phase (same error on two hosts, or 3 hours after the cutoff commit: the
  regeneration is missing and the machine removed); §11, the campaign is published only after the owner's go on the
  rehearsal's report.

## Changes after the final audit (5 Dec 2026)

- `check_campaign.py` writes the draw verified from git into CHECKS.json; `analyze_campaign.py ROOT` takes the drawn
  seeds from there only (it no longer takes a draw file chosen by whoever runs it).
- `check_campaign.py`: a regeneration commit dated more than 3 hours after the cutoff commit counts as missing.
- Names: `DRAW_<LABEL>.json` everywhere. Tested on the dress rehearsal's line: checks ok, analysis 9/9 as before.

## First rehearsal stopped, and the changes after it (5 Dec 2026)

Freeze F = 987976b9, rehearsal publishing 7f318d9c, draw 4bd1f5b4 (15 seeds, 15 machine sessions).
- **Procedure failure:** a fresh session's clone is shallow and detached, with no origin/main; `identity()` failed
  at the first record commit on every machine (after stage D). Nothing was pushed. Fixed: `run_machine.py` and
  `cutoff.py` fetch main first (deepened when the clone is shallow).
- **Machine checks:** the reference replay passed on all 15 hosts (at start and at restart): byte-identical results
  across fresh hosts.
- **Stage D on the 15 drawn circuits** (all 15 machines reported, K12 last): 13 eligible; 2 ineligible (K01 74326,
  K14 76805), both "end-to-end checks failed:
  win_no_owner, late". Diagnosis on 74326: B placed 30 uV on the firing side of its single-read boundary fires when
  read alone but stays silent in the race (A read at the same time); it fires from 60 uV on that side. Reading A and
  B together moves the boundary by 30 to 60 uV on that circuit. Fixed: `calib_order.py` step 1b measures the race
  boundaries (A and B read together, `ordrive.pair_read`) and places A and B, and the end-to-end checks, relative to
  them.
- PREDICTION.md §3 (race boundaries) and §11 (how a new freeze is made on the same branch).
- After review: branch names carry the first 8 hex digits of the publishing commit
  (`research/order-campaign-<label>-<P8>-Knn`, `-cutoff`, `-regen-Knn`), so a superseded rehearsal's branches never
  meet the next one's and no branch ever has to be renamed or deleted; `check_campaign.py` unshallows its clone and
  fetches the freeze line and the cutoff commit before checking.
- Fresh sessions: `ngspice` fails to install until `apt-get update` has run; MACHINE_PROMPT step 0 runs it first.
  The regeneration and the checks fetch the cutoff by its branch name (a fetch by commit can be refused) and check
  that the branch tip is the cutoff commit.

## R's coincidence window (5 Dec 2026)

Concern (from the CELL.md model only): if A and B reach R more than about 1.1 tu apart, R fires but still writes the
port that arrived first, which would make the written mark wrong in a race where both cells fired; the campaign did
not flag it. Measured in SKY130, noiseless, R at its placement, gate open, both ports at 0.49, gap scan
(`gapscan` in the session's scratchpad, then `ordrive.gap_read`):

| circuit | R fires for gaps (tu) | outside the window | inside the window |
|---|---|---|---|
| 74326 | -0.30 to +0.32 | silent, each port one dose (-1.35 mV) | fires, no write (< 0.001 mV) |
| 76805 | -0.30 to +0.32 | silent, -1.347 / -1.348 mV | fires, no write |
| 53315 | -0.32 to +0.30 | silent, -1.357 / -1.354 mV | fires, no write |

The transition is binary on all three: no read fired and wrote. Beyond the window R stays silent and both ports
write, so the race is and_miss (out of count), not a wrong mark. Two checks are added so that the campaign would see
the concern if it occurred:
- **Stage D, step 3b** (`calib_order.py`): R's window read on a fixed grid of 19 gaps (to ±1.5 tu); any read that is
  neither "fires, no write" nor "silent, one dose on each port", or a firing gap outside the run around 0, makes the
  instance ineligible; the window is recorded (`r_window_tu`, `r_window_reads`).
- **Analysis** (`analyze_campaign.py`, report only): R's writes during each noisy race against the race history in
  the reference trace (dose count per port within 0.25 dose), and the largest arrival gap. On the 9 runs of the
  local dress rehearsal: all agree (written ports -1.342 to -1.361 mV, others below 0.001 mV). A mismatch in the
  rehearsal stops the campaign (§11).

## Race boundaries: rounds until they converge (5 Dec 2026)

On 76805 B's race boundary moved by 21.6 uV between its first scan (A at its single-read placement) and its second
(A at its race placement), so one round was not shown to be enough. Step 1b now repeats the A then B scans until B
moves by less than 10 uV (twice the bisection resolution: two scans of the same boundary from differently centred
intervals can differ by up to one resolution step) from one round to the next, at most 4 rounds, otherwise the
instance is ineligible. The first round is the previous procedure (same scans, same tags), so a circuit that already
converged gives the same values.

## After the audit of these changes (5 Dec 2026)

- `regen_machine.py`: the start check accepted only HEAD = the draw commit, so a regeneration whose push was refused
  could not be resumed (HEAD is then its kept record commit). It now requires the draw commit to be an ancestor of
  HEAD with `DRAW_<LABEL>.json` unchanged.
- Window gaps are all on the 0.02 tu time grid (±0.26 and ±0.36 instead of ±0.25 and ±0.35, which `snap` rounded),
  so the recorded gaps are the applied ones.
- The analysis counts R's writes in each instance's own R dose (`r_dose_mV`), not a fixed -1.35 mV, and reports a
  trace without `vstore` instead of failing.
- PREDICTION.md, "In one page": "The goal" is replaced by a motivation paragraph (marked as not what the campaign
  tests) and "What this campaign tests" (wording agreed with the owner); it changes the frozen text's hash.
- Tested on 76805 (dev session, patched code): **not eligible**, "b_pair5: transition zone of width 48 uV" (limit
  10 uV). Round 1 left B moving by more than 10 uV; in round 2, B's race scan (A at its race placement) is
  non-monotonic over 48 uV, wider than the 30 uV placement margin. This is the cause of the 21.6 uV difference seen
  with the single round: on that circuit the race boundary is not sharp, and the frozen zone rule now refuses it
  (in the first rehearsal's procedure it would have counted as eligible). The rounds completed so far are now kept in
  CALIB.json when a round stops (`boundary_race_rounds`).
- Final code, two full stage D runs: **74326** (the circuit that stopped the first rehearsal; dev session) eligible,
  2353 s, race boundaries converged in 1 round (B moved 0.8 uV), window [-0.3, 0.3] tu, every window read clean
  (fires with no write, or silent with 1.000-1.003 dose per port), 3 checks passed. **53315** (local) eligible,
  2642 s, boundaries identical to its earlier one-round calibration (round 1 is the previous procedure), window
  [-0.3, 0.3] tu, outside reads 0.999-1.000 dose. Step 3b adds about 6 min per circuit.

## Final audit before the second freeze (5 Dec 2026)

- `research/circuit/blocks.spice` (included by every deck) was in no frozen list: added to SHARED and Appendix A.
- Cutoff: the regenerations have 3 hours from the cutoff commit, but the cutoff was to be pushed only after the
  owner's go, so a late go would have made every regeneration "missing". Owner's decision: his go for the rehearsal
  or the campaign covers the cutoff push in advance; `cutoff.py` runs once, with push, when the machines' phase ends.
- 5 % cap: a removed machine's runs left the 5 % count, so a removal could lift NOT REACHED to CONFIRMED (against
  "a failed check can only lower a verdict"). Removed machines' planned and not-completed runs now stay in the 5 %.
  The regeneration replays not-completed runs in parallel, so time-limit runs fit in its window.
- `check_campaign.py` reports every `BARRIER` line of each machine's log (a §11 stop that only the machine log
  showed), and checks the regeneration branch: one regeneration commit on the draw commit, frozen files matching.
- `analyze_campaign.py`: a run-name anomaly on a removed machine is reported only, like the other anomalies.
- Text: §3 lists the 4 probes per round of the race-boundary scans; the calib_order docstring places A and B at the
  race boundary; §10 says runs whose noise seed was not applied are not replayed; §11, the cutoff files stay on their
  branches, and a `rehearsal2` that misses coverage means a new freeze.
- MACHINE_PROMPT: `mkdir -p machine_log` / `regen` before redirecting output; durations (machine about 3 h,
  regeneration about 1 h). README durations.
- `dev_tests/08_window_and_rounds`: the final-code stage D outputs (53315 local, twice for reproducibility; 74326
  from the dev session; 76805's file was corrupted in transfer, its cause is quoted above).

## Second rehearsal (5 Dec 2026)

Under the second freeze (F = 613fada2, P = 87c32981, D = 5fae9d80), 15 machines. The procedure ran clean end to end
(machines, cutoff, 15 identical regenerations, checks, analysis; details in `dev_tests/09_second_rehearsal`). The
analysis found one misclassified counted run among 103: `o75849_4`, a tie in which the landed cell B fired at
level 1 but not at level 2 (class OTHER instead of TIE), so the main claim is REFUTED for this rehearsal and the stop
rule applies. Cause under study: the noiseless margin of a landed cell at level 2 is only about 0.21-0.25 dose
(0.209 for 75849's B), small against the read noise. Next: revise the read levels (or add a margin rule) with a
noisy miss-rate measurement, then a new, clean preregistration in its own folder that cites this one as its
development record.

Independent audit of the miss (5 Dec 2026): confirmed. The writes are binary and clean; the level-2 margin of a
landed cell is 0.20-0.26 dose in every read, against a read noise of about 0.075-0.11 dose. In the frozen verifier,
A/B level 2 decides landed or not, A/B level 1 matters only for cells in air (control and out-of-count runs), and
only level 2 of R's ports is used. Since the two margins that compete add up to 1 - (shift2 - shift1), the 0.25/0.75
pair cannot give more than about 0.25 dose. The audit's recommendation for the next preregistration: level 1 at
0.35-0.4 dose, level 2 at 0.5 dose, R's read amplitude anchored with a blank port on its boundary at dvf = 0, and a
stage D rule requiring every decisive noiseless margin to be at least 0.35 dose; validated first by a noisy
miss-rate measurement against margin and a noisy end-to-end batch, on development seeds only. The verifier and
ordrive.py stay unchanged.

## Closing (5 Dec 2026)

A second audit asked whether the effort (tuning the A/B read levels) was aimed at the right target. It was not, for
the main claim: in the frozen verifier R's ports alone decide the order, and the A/B reads carry no order
information; `o75849_4` was refuted by a readout of B while R was right. On the rehearsal's data, read after the fact
(`dev_tests/10_r_only_analysis`): the order read from R alone is correct in 103 of 103 counted runs and 12 of 12
control runs; R's level-2 read margins are 0.48-0.52 dose on all 13 circuits (against a read noise of about 0.08
dose); R's mark is stable to 0.001 dose through the owner phase; A and B's doses are the same whatever the story.
The audit also noted that the claim is largely structural in this design (R's gate is closed during the owner phase
and the holder can reach neither R nor the winner).

A new preregistration was designed (order read from R alone as the main verdict, a refuting check of the physical
record, the A/B readout as a separate verdict with each verify read repeated three times and a majority vote, and a
stage D rule on R's level-2 margins). It was not run: about 100 machine-hours for a modest, mostly structural result
that the data above already make very likely. The owner decided to stop the campaign here and keep this folder as
its record.
