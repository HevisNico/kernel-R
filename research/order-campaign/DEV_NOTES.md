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
  files), never reruns (refuses if runs/SEED/ exists), one atomic file per run and kind (verify, seedcheck, truth,
  failed), time limit per run.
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
  verify reads and the end) is 330 to 730 uV, against 0.6 uV in the noiseless checks. Not explained yet. A likely
  cause, not verified, is that the injected noise reaches the stored-voltage node, so that a single sample of it is
  noisy and does not measure a write. To be understood before the freeze.
