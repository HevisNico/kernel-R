# Margin window and trim for one training group

Lean 4.35.0, core library only (no Mathlib), built like
`research/learned-coincidence`. Run `./check.sh` from a clean checkout: it
builds the seven learned-coincidence modules this study imports, then
`MarginWindow.lean`, `MarginBridge.lean`, `MarginCellTrim.lean`,
`MarginUniform.lean` and `MarginStrong.lean` with warnings as errors, then
`MarginAudit.lean`, which fails if any constant of the five study modules
uses
an axiom other than `propext`, `Classical.choice`, `Quot.sound`, and prints
`#print axioms` for the main theorems. The output of the last run is in
`check-output.txt`. No `sorry`, no `admit`, no new axiom.

## Two models

- **Guarded `Cell`** (`MarginWindow`, `MarginBridge`, `MarginCellTrim`,
  `MarginUniform`, `MarginStrong`): natural-number scores of
  `Layered.Cell` in `research/learned-coincidence`. Core Lean, `check.sh`.
- **Physical kernel R** (`MarginNative`): the native real-valued cell of
  `research/recursive-learning/native` on top of `proof/lean/KernelR`
  (charge `q`, stored log-gain `z`, rest charge `1/10`, canonical pulses
  `readyPulse`, dose `8·(upper - lower)` set by the ERROR and READY
  thresholds). Mathlib, `check-native.sh` (output in
  `check-native-output.txt`).

No existing theorem links the native cell to `Layered.Cell` (only fitted
development instances import `Layered`). The two parts are therefore
separate. The guarded window is the integer case of the native one
(`isFirstReach_cast`, `phaseAt_cast`), but no theorem derives a guarded
`Cell` from a native cell.

## Model

One training group: after `k` writes its score is `s0 + D * k` (natural
numbers). The stop `n` is the least `k` with `threshold ≤ s0 + D * k`
(`IsFirstReach`). For a positive stop, the phase is
`φ = threshold - (s0 + D * (n - 1))`, and `0 < φ ≤ D`. The window with error
`E` is `E < φ ∧ φ + E ≤ D` (`Window D E φ`).

## What is proved

`MarginWindow.lean`
- `trainClauses_iff_window`: for a positive least reaching stop, the two
  training clauses of `Cell.Valid` (`∀ k < n, S k + E < threshold` and
  `threshold + E ≤ S n`) hold iff `Window D E φ`.
- `windowCount_eq`: among the `D` phases `1, …, D`, exactly `D - 2E` satisfy
  the window (truncated subtraction: none when `2E ≥ D`, see
  `windowCount_zero`; `windowCount_of_le` for `2E ≤ D`).
- `allRoom_count`: for groups `(D_i, E_i)` with independent phases (all
  vectors with coordinate `i` in `1, …, D_i`), the number of vectors giving
  room to every group is the product of the `D_i - 2E_i`.
  `phaseVectors_total`: the number of vectors is the product of the `D_i`.
  `allRoom_fraction` states the fraction form cross-multiplied on naturals
  (no rationals are used): good · ∏ D_i = total · ∏ (D_i - 2E_i).
- `trim_exists`: if `s0 + D ≤ threshold`, for any target in `[1, D]` there is
  a trim `t < D` such that the group with initial score `s0 + t` has a
  positive least reaching stop and phase exactly the target.
- `window_centre_iff`, `trim_centre`: the trim target is `⌈D/2⌉ = (D+1)/2`
  (the ceiling; the floor is `0` for `D = 1`, which is not a phase). At that
  phase the window holds iff `2E < D`. `window_exists_iff`: some phase has a
  window iff `2E < D`, so no target does better.
- Imprecise trim, `|φ - D/2| ≤ δ`, written `2φ ≤ D + 2δ ∧ D ≤ 2φ + 2δ`
  (`Near`). `window_of_near`: `2(E + δ) < D` is sufficient.
  `window_all_near_iff`: over the phases `1, …, D`, when the band is
  non-empty (`D` even or `δ > 0`) and inside `[1, D]` (`2δ < D`), every
  phase in the band has a window iff `2(E + δ) < D`, so that bound is
  exact.
- Sanity check: `windowCount 8292 1360 = 5572`, and
  `0.671 < 5572 / 8292 < 0.673` (cross-multiplied); `#eval` prints `5572` and
  `0.671973`.

`MarginBridge.lean` (against `Cell.Valid` of
`research/learned-coincidence/LayeredMonotoneTarget.lean`, unchanged)
- `cell_stop_spec`: `Cell.stop` is at most `maxWrites + 1`; when at most
  `maxWrites` the score reaches the threshold there, and every earlier score
  is below it.
- `cell_groupScore_affine`: for `copy`, `both`, `either` and a used group,
  `groupScore g k = groupScore g 0 + step * k` with `step = dose · ports`
  (ports: 1 for copy and either, 2 for both).
- `cell_train_iff_window`: for such a group with `0 < stop ≤ maxWrites`, the
  two training clauses hold iff `Window step trainError φ`, with
  `φ = threshold - groupScore g (stop - 1)` (`cellPhase`).
- `cell_anchor_iff`: the anchor clause at the stop with error `E` is
  `φ + E ≤ step`, the upper half of the window.
- `cell_valid_copy_iff`, `cell_valid_both_iff`, `cell_valid_either_iff`:
  `Cell.Valid` is **equivalent** to the conjunction of
  - `0 < dose`;
  - for each used group: `0 < stop ≤ maxWrites`, `Window step trainError φ`
    and `φ + testError ≤ step` (anchors);
  - the rail clause `∀ a, gain expectedWrites a < rail`, unchanged;
  - silent masks, which the windows do not imply:
    - copy: `help + initialGain 1 + testError < threshold` (mask `{1}`, the
      unused port; the empty mask follows from it);
    - both: for `a = 0, 1`,
      `help + initialGain a + dose · stop + testError < threshold`
      (single-port masks; the empty mask follows);
    - either: `help + testError < threshold` (empty mask).

`MarginCellTrim.lean` (the trim at `Cell` level)
- The trim is `trimCell p τ`: `initialGain a` becomes `initialGain a + τ a`;
  nothing else changes. Raising `help` instead would raise every silent
  score, the empty mask included, so the trim acts on initial gains:
  - copy: port 0 only (`copyTrim t`); the unused-port silent clause is then
    unchanged;
  - either: port `g` by its own trim `t g`, one per group; the empty-mask
    silent clause is unchanged;
  - both: the group reads both ports, so a total trim is split as `t0 + t1`
    (`bothTrim t0 t1`); the single-port silent clauses depend on the split.
- Explicit trim, `trim_spec`: `trimShift = (thr - s0 - target) % D` and new
  stop `trimStop = (thr - s0 - target) / D + 1`; the phase is then exactly
  `target`, and the score at the new stop is `thr - target + D`. The
  precondition is `s0 + target ≤ thr`, weaker than the earlier
  `s0 + D ≤ thr`, and it is needed: `trim_target_needed` shows any trim
  `t ≥ 0` giving a positive phase `target` has `s0 + t + target ≤ thr`.
- The stop can change: `firstReach_shift` shows a trim `t < D` lowers the
  least reaching stop by at most one (`n ≤ m ≤ n + 1`).
  `cell_stop_of_firstReach`: on the cell, `stop ≤ maxWrites ↔ n ≤ maxWrites`,
  and then `stop = n` and the cell phase is the target.
- Exact validity after a trim, for any trim reaching phase `φ` at stop `n`:
  - `trimmed_copy_valid_iff`: valid iff `n ≤ maxWrites`,
    `Window dose trainError φ`, `φ + testError ≤ dose`, the rail at the new
    stop (`initialGain 0 + t + dose·n < rail` and `initialGain 1 < rail`),
    and `help + initialGain 1 + testError < threshold`.
  - `trimmed_either_valid_iff`: for each group `n g ≤ maxWrites`, window and
    anchor half-window for `φ g`; rail `initialGain a + t a + dose·n a < rail`
    for each port; `help + testError < threshold`.
  - `trimmed_both_valid_iff`: `n ≤ maxWrites`, `Window (2·dose) trainError φ`,
    `φ + testError ≤ 2·dose`, for each port the rail
    `initialGain a + t_a + dose·n < rail` and the silent clause
    `help + initialGain a + t_a + dose·n + testError < threshold`.
- Centred trim (target `⌈step/2⌉`): the window and anchor conditions become
  exactly `2·trainError < step` and `2·testError ≤ step`
  (`copy_centred_valid_iff`, `either_centred_valid_iff`,
  `both_centred_silent_split_iff`; for both, `⌈2·dose/2⌉ = dose`).
  Sufficient corollaries `copy_centred_valid`, `both_centred_valid` (and
  `either_centred_valid_iff`, right to left): `2·max(trainError, testError)
  < step` plus the side conditions after the trim (new stop ≤ maxWrites,
  rail, silent clauses) give `Cell.Valid`.
- The centre is not always the best target: `exists_phase_iff` shows some
  phase meets the window with the training error and the anchor half-window
  with the test error iff `trainError + max(trainError, testError) < step`,
  with phase `trainError + 1`. When `testError ≤ trainError` this is the
  centred condition; when `testError > trainError` it is weaker.
- Splitting the trim of a both cell:
  - `both_split_iff`: a split keeping the rail and both silent clauses
    exists iff each port's cap (`bothCap`, the smaller of its silent slack
    and its rail slack at the new stop) is positive and
    `t + 2 ≤ cap 0 + cap 1`.
  - `both_silent_split_iff` (silent clauses only) gives the exact
    obstruction: a split exists iff each single-port clause holds with no
    trim on its port and `help + 2·dose + 2·testError + 2 ≤ threshold + φ`.
    The second condition does not depend on the gains or on the split: the
    two single-port scores always add up to `help + threshold - φ + 2·dose`.
    So a split cannot always be found. With the centred target `φ = dose`
    the condition is `help + dose + 2·testError + 2 ≤ threshold`
    (`both_centred_silent_split_iff`).
- `node_valid_trim`: a trim changes no gate, source, delay or stimulus, so a
  node whose structural part is valid (`NodeStructValid`: everything in
  `Node.Valid` except the validity of its own cell) and whose trimmed cell is
  valid is a valid node. The untrimmed cell need not be valid.
  `node_valid_iff`: `Node.Valid` is cell validity plus `NodeStructValid`. This study does not
  re-check the training or read calibration premises of the layered
  recognition theorem for trimmed cells.

`MarginUniform.lean` (phase uniformity as a counting theorem)
- `phaseOf s0 D thr = (thr - s0 - 1) % D + 1` is the phase at the least
  reaching stop of any start `s0 < thr` (`phaseOf_spec`,
  `phaseAt_eq_phaseOf`).
- `phaseStarts_period`: over any `D` consecutive starts below the threshold,
  each phase `1, …, D` occurs exactly once.
- `phaseStarts_bounds`: over `L` consecutive starts below the threshold, each
  phase occurs `⌊L/D⌋` or `⌈L/D⌉` times (upper bound written
  `L / D + min (L % D) 1`).
- `roomStarts_bounds`: with `L = D·q + s` and `w = D - 2E`, the number of
  starts with room lies in `[q·w + (s + w - D), q·w + min s w]` (truncated
  subtraction); whether they are tight is not proved. `roomStarts_periods`: exactly `q·w` when `D`
  divides `L`. `roomStarts_near_fraction`: `|D·count - L·w| ≤ D·w`, that is
  the count is within `w = D - 2E` of `(L/D)·(D - 2E)`.
- `roomAll_count`: for groups with independent starts over a product of
  intervals, the number of start vectors with room for every group is the
  product of the per-group counts; `roomAll_periods`: if every interval
  length is a multiple of its step, it is `∏ (L_i / D_i)·(D_i - 2E_i)` out of
  `∏ L_i` vectors (`startVectors_length`); `roomAll_bounds` gives the
  general product bounds. All intervals must lie below their thresholds.
  So "room fraction ≈ ∏ (1 - 2E_i/D_i)" is a theorem about counts of start
  scores when the start scores sweep at least whole steps. It says nothing
  about which start scores a real circuit has.

`MarginStrong.lean`
- Imprecise trim, `near_window_all_iff`: every phase in `[1, D]` within `δ`
  of `D/2` has the window with the training error and the anchor
  half-window with the test error iff `2(trainError + δ) < D` and
  `2(testError + δ) ≤ D + D % 2` (band non-empty: `D` even or `δ > 0`; and
  `2δ < D`).
  - `copy_near_valid_iff`, `either_near_valid_iff`, `both_near_valid_iff`:
    the cell trimmed (by the explicit trim, with the greedy split for both)
    to every phase of the band is valid iff these two error conditions hold
    and the side conditions (`copySide`, `eitherSide`, `bothSide`: new stop
    `≤ maxWrites`, rail, silent clauses or caps criterion) hold on the band.
    Precondition: initial score plus one step at most the threshold.
  - `copy_near_valid`: sufficient form for any trim landing in the band.
- Computable split for both: `bothGreedy` fills port 0 up to just below its
  cap and puts the rest on port 1. `bothGreedy_ok_iff`: it keeps the rail
  and both silent clauses iff the criterion of `both_split_iff` holds;
  `bothGreedy_iff_exists`: some split works iff the greedy split works.
  `bothSilentGreedy_iff_exists`: the same for the silent clauses alone.
  `bothTrimmed_valid_iff`: exact validity of the cell trimmed to a phase
  with the greedy split.
- Whole cascade: `cascadeTrim c plan` replaces every cell by
  `trimCell cell τ` and keeps gates, sources, delays, stimuli and timings.
  `cascadeTrim_predict`: same prediction. `cascade_valid_iff`:
  `Cascade.Valid` is structural validity (`StructValid`: lower layers, slot
  timings and routing of every node) plus validity of every cell
  (`CellsValid`). `cascadeTrim_valid`: if `c` is structurally valid and
  every trimmed cell is `Cell.Valid` (`TrimValid`), the trimmed cascade is
  `Cascade.Valid`. The original cells need not be valid: this is the case a
  trim is for. `cascadeTrim_valid_of_valid` keeps the earlier form.
- `trimmed_recognition` applies `layered_monotone_recognition_one_sided` to
  the trimmed cascade. Its premises split as follows.
  - Cell and structure premises (`Cascade.Valid` of the trimmed cascade):
    `Cell.Valid` of each trimmed cell is proved per cell (the
    `trimmed_*_valid_iff` and `*_near_valid_iff` theorems give exact
    conditions); the original cells need not be valid. Routing (sources,
    delays, stimuli and the inputs each group sees) and slot timings are
    unchanged, so `StructValid` of the original cascade is enough.
  - `rescue_example`: a one-layer cascade whose copy cell (gains `(1, 0)`,
    threshold `100`, dose `10`, errors `2`) is not valid (phase `9`), so the
    cascade is not `Cascade.Valid`; it is structurally valid and its cell
    trimmed by `4` (phase `5`) is valid, so `trimmed_recognition` applies
    (`rescue_recognition`).
  - Run-record premises: `TrainingSeparation`, `TrainingCalibration` and
    `ReadCalibration`, stated for the run records of the trimmed cascade.
    They are not touched here and must be checked on each run. They
    mention cell values (scores with the trimmed gains, thresholds, write
    counts), so records checked against the untrimmed cells do not carry
    over.
  - Conclusion: the trimmed cascade is trained and every test read equals
    the prediction of the original cascade.

`MarginNative.lean` (physical kernel R)
- Existing results used, unchanged:
  - `readyPulse_from`, `response_strictMono_pulse`, `response_one_pos`,
    `response_one_lower` and `pulseFires_of_peak`: the pulse, its response
    and the firing test;
  - `needIs_of_peaks` and `Trained.counts` (`Search/SelfCalibratedProbe.lean`):
    the need and the training count;
  - `firingLogGain` and `needCentre` (`Search/NeedTolerance.lean`);
  - `silent_room` (`Training/TrainingLoop.lean`);
  - `PhysicalBox` and the `RestState` cap clause.
- `pulseFires_rest_iff`: from the exact rest charge `1/10`, a pulse reaches
  `level > 1/10` iff `z ≥ firingLogGain level`. So the native training
  ladder `z₀ + k·d` is affine in the stored log-gain, and the stop is the
  least reaching write (`native_stop_iff`). It exists for every start below
  the firing log-gain (`rfirstReach_exists`, via `⌈·⌉`), and the phase
  `φ = firingLogGain level - z_{m-1}` lies in `(0, d]`.
- Window, exactly, in log-gain units:
  - `native_clauses_iff`: `z_k + E < F` for every silent write and
    `F + E ≤ z_m` iff `E < φ ∧ φ + E ≤ d`;
  - `native_window_iff`: every start within `E` keeps the same stop iff
    `E < φ ∧ φ + E ≤ d`.
- `restPeak_margins`: the last silent read peaks at
  `level - A·(1 - e^{-φ})` and the first firing read at
  `level + A·(e^{d-φ} - 1)`, with `A = level - 1/10`.
- Whole rest-charge band and training count:
  - `native_window_needIs`: with `1/8000 + E < φ` and `φ + E ≤ d`, every
    start within `E` satisfies `NeedIs` with need `m`. The `1/8000` covers
    rest charges up to `1/10 + 10⁻⁴` (`firingLogGain_band_gap`).
  - `native_window_trained`: then any `Trained` record of `n` pulses writes
    exactly `min n m` doses, and the other pulses fire.
- Trim as a shift of the stored log-gain by `t ∈ [0, d)`:
  - `native_trim_shift`: the stop becomes the old stop or the old stop
    minus one.
  - `native_trim_exists`: an explicit `t` gives any target phase in
    `(0, d]` when `z₀ + target ≤ F`. That precondition is needed
    (`native_trim_needed`).
  - `native_centre_iff`: at `d/2`, the window holds iff `2E < d`.
  - `needCentre_phase`: the start gain `needCentre` used by the existing
    native search has phase exactly `d/2`. That search already places
    every probe at the centred phase.
- Physical domain:
  - `cap_lower`: every cap of a cell in `PhysicalBox` is at least `18/5`.
  - `trimmed_start_below_cap`: a trimmed start below the firing log-gain
    satisfies the `RestState` cap clause `z ≤ log cap` (for FIRE levels in
    `[19/20, 21/20]`).
  - `trained_below_cap`: the log-gain at the stop is strictly below
    `log cap` (dose thresholds as in `stop_training_exists`), so the
    saturation `min(log C, ·)` of the memory law never clips.
  - Other `RestState` clauses (charge, sensors, recovery, energy) do not
    involve `z` and are unchanged by the trim. `stop_training_exists` and
    the other run theorems are not re-run on trimmed states here.

## Assumed, not proved

- No bridge from the native cell to `Layered.Cell` exists or is built here:
  the guarded results are about `Layered.Cell`, the native ones about the
  native cell; `isFirstReach_cast` and `phaseAt_cast` only say that the
  guarded window is the integer instance of the native window.
- Native: the exact window is at the exact rest charge `1/10`; over the
  rest-charge band only the sufficient form with the `1/8000` allowance is
  proved, since existing lemmas bracket firing within `1/8000` in log-gain
  there. The trim is a change of the start log-gain; how a circuit would
  apply it (a bias pulse train, a preset) is not modelled, and the run
  theorems (`stop_training_exists` and the execution constructors) are not
  re-instantiated for trimmed states.

- Which start scores real cells have. `MarginUniform.lean` proves that start
  scores sweeping whole steps give the room fraction exactly (and close to
  it otherwise); that the mismatch of a real circuit sweeps start scores
  this way, independently across groups, is the post hoc campaign-v6
  observation and is not proved.
- The trim of `MarginWindow.lean` needs `s0 + D ≤ threshold`; the explicit
  trim of `MarginCellTrim.lean` needs only `s0 + target ≤ threshold`, which
  is necessary.
- The run-record premises of the recognition theorem (training separation,
  training and read calibration) for a trimmed cascade are not addressed:
  the trim is a change of the `Cell` record, not of a circuit.
- Nothing is claimed about circuits, noise or campaigns beyond the
  statements above. `trainError` and `testError` are taken as given numbers.
