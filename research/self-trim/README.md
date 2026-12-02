# Self-trim: one fractional write from a read-only measurement

This study builds on `research/margin-trim` and changes none of its files.
There, the trim is a shift of the initial gain whose value is chosen from
outside (an ideal trim). Here the cell computes the shift from its own
measurement and applies it with its own write path, in three steps:

1. **Measure.** Read with the write gate closed (a read writes nothing) to
   locate the crossing `c`, the score (guarded) or log-gain (native) the
   group still needs to reach the threshold. The result is a value `ĉ` with
   `|ĉ - c| ≤ ε`.
2. **Trim.** Write one fractional dose `t' = (ĉ - T) mod D`, where `T` is the
   target phase and `D` the step.
3. **Train.** Normal training then resumes with the normal dose.

There are two parts, built like the margin-trim study:

- **Guarded part** (`SelfTrim.lean`, `SelfTrimCell.lean`, `SelfTrimRound.lean`): core Lean 4.35.0,
  no Mathlib. `./check.sh` builds the learned-coincidence and margin-trim
  modules it imports, then the three study modules with warnings as errors,
  then `SelfTrimAudit.lean`. The output is in `check-output.txt`.
- **Native part** (`SelfTrimNative.lean`, `SelfTrimNativeRound.lean`): Mathlib, through the native
  package of `research/recursive-learning/native`. `./check-native.sh` gets
  the Mathlib cache, builds `Search.NeedTolerance` and
  `Search.SuccessiveSearch`, then `MarginWindow`, `MarginNative`, the two
  study modules and `SelfTrimNativeAudit.lean`. The output is in
  `check-native-output.txt`.

Each audit fails if any constant of the study modules uses an axiom other
than `propext`, `Classical.choice` and `Quot.sound`, then prints
`#print axioms` for the main theorems. The proofs use no `sorry`, no `admit`
and no new axiom.

## Guarded model

Notation:

- `c = thr - s0`: the crossing of a group with initial score `s0`.
- A measurement `ĉ` within `ε` of `c` means `ĉ ≤ c + ε ∧ c ≤ ĉ + ε`.
- `selfShift ĉ D T = (ĉ - T) % D` and `selfStop ĉ D T = (ĉ - T) / D + 1`.

### 1. Measurement

The read comparator is a hypothesis, `∀ b, fires b = decide (c ≤ b)`. Here
`b` is a probe offset added to the read score only. The `Cell` record has no
read-only offset, so the swept read parameter is an assumption of this model.

- `ladder_measure`: probes `0, r, …, r·n` with `c ≤ r·n` give
  `c ≤ ĉ ≤ c + (r - 1)`, using at most `n + 1` reads. So `ε = r - 1`, and the
  error is one-sided.
- `bisect_measure`: with `0 < c ≤ 2^K`, `k` reads give
  `c ≤ ĉ < c + 2^(K-k)`. The range is divided by `2^k`, and `K` reads give
  `c` exactly.

### 2. A fractional write is a trim

Gains are tracked by `doseGain p ws a` (initial gain plus the doses written
on port `a`).

- `fracWrite_eq_trim`: one write of dose `u` on the ports of group `g`,
  followed by `k` normal writes, gives on every port the gain of
  `trimCell p τ` after `k` writes, with `τ = maskWrite (groupMask g) u`. The
  trimmed-cell theorems of `MarginCellTrim` and `MarginStrong` therefore
  apply unchanged.
- Gate by gate:
  - `copy_maskWrite`: for copy, `τ = copyTrim u`.
  - `either_maskWrite`: for either, the write trims port `g` alone.
  - `both_maskWrite`: for both, one group write is `bothTrim u u`.
  - `portWrites_eq_trim`: two per-port writes `t0`, `t1` give
    `bothTrim t0 t1`.

### 3. One group

- `selfShift_eq`: the self-trim with measurement `ĉ` is the explicit trim
  `trimShift` of `MarginCellTrim` to the phase `φ = T + c - ĉ`.
- `self_trim_spec`: assume `s0 + D ≤ thr`, a measurement within `ε`, and
  `ε < T`, `T + ε ≤ D`. Then `selfShift ĉ D T < D`, the stop is positive and
  least, and the phase is exactly `T + c - ĉ`, so `|φ - T| ≤ ε`. In natural
  numbers there is no rounding: `δ = ε`.
- `band_iff`: quantifying over all measurements within `ε` is the same as
  quantifying over the band `[T - ε, T + ε]`. Every phase of the band is
  realised, and no other.
- **Exact requirement on ε:**
  - `self_room_iff`: for every measurement within `ε`, the window
    (training error) and the anchor half-window (test error) hold iff
    `trainError + ε < T` and `T + ε + max(trainError, testError) ≤ D`.
  - `self_room_exists_iff`: some target works iff
    `trainError + max(trainError, testError) + 2ε < D`, with
    `T = trainError + 1 + ε`. With `ε = 0` this is `exists_phase_iff`; with
    equal errors `E` it is `2(E + ε) < D`.
- `selfPhase_near`: with the centred target `⌈D/2⌉`, the self-trimmed phase
  lies in `Near D (ε + D % 2)`. This is `δ = ε` for even `D`.

### 4. Range

There are two ways to cover the crossing: probe over the whole range `c`
(up to about `maxWrites · D`), or first climb with `j` normal writes to
within one period of the crossing and then probe over a range of at least
`D`.

- `selfShift_add_steps`: adding whole steps to `ĉ` does not change the
  shift.
- `trimShift_climb`: the shift depends only on the crossing modulo `D`.
  After `j` normal writes, the start `s0 + D·j` gets the same shift.
- By `trim_spec`, the score at the trimmed stop is `thr - φ + D` whatever the
  start. So climbing first and probing a short range ends in the same
  trained score.

### 5. Cell level (exact)

All three gates assume the precondition of `MarginStrong`: initial score
plus one step at most the threshold.

- **Copy:**
  - `self_copy_valid_iff` (any target `T`): the self-trimmed cell is
    `Cell.Valid` for every measurement within `ε` iff
    `trainError + ε < T`, `T + ε + max(trainError, testError) ≤ dose`, and
    `copySide` (new stop ≤ maxWrites, rail, unused-port silent clause) holds
    on the band.
  - `self_copy_near_valid_iff`: for an even dose and `T = dose/2`, the
    condition is exactly the right-hand side of `copy_near_valid_iff` with
    `δ = ε`.
- **Either:** `self_either_valid_iff` measures each group separately. The
  cell is valid iff the same error conditions hold with step `dose`, and
  `eitherSide` holds for every pair of phases of the band.
- **Both, two per-port fractional writes** realising the greedy split of
  the total shift (`selfBoth`, which equals `bothTrimmed` at the realised
  phase, `selfBoth_eq`):
  - `self_both_valid_iff` (any `T`, step `2·dose`): valid iff the error
    conditions hold and `bothSide` holds on the band. `bothSide` is the new
    stop plus the caps criterion, which protects the single-port silent
    clauses and the rail.
  - `self_both_near_valid_iff`: with `T = dose`, the condition is exactly
    the right-hand side of `both_near_valid_iff` with `δ = ε`.
- **Both, one group write** of dose `u = ⌊t/2⌋`, where
  `t = selfShift ĉ (2·dose) T`. One group write adds `u` to both ports, so
  an odd `t` cannot be realised.
  - `self_both_group_spec`: same stop, phase `T + c - ĉ + t % 2`, in
    `[T - ε, T + ε + 1]`. The rounding is one-sided, `δ = ε + 1`, and needs
    `T + ε + 1 ≤ 2·dose`.
  - `self_both_group_valid_iff`: exact validity for each measurement, with
    the symmetric split `(u, u)`. The rail and silent clauses must hold for
    that split; the greedy split is not available with one group write.
  - `self_both_group_window`: window and anchor hold when
    `trainError + ε < T` and
    `T + ε + 1 + max(trainError, testError) ≤ 2·dose`. With `T = dose`, the
    rounded phase lies in `Near (2·dose) (ε + 1)`.

### 6. Counting corollary

`self_roomAll_count` uses the groups of `MarginUniform`, each with an error
bound `ε` and a measurement function. Assume, for every group:

- `2E + 2ε < D`;
- every start at least one step below the threshold
  (`a + L + D ≤ thr + 1`);
- every measurement within `ε`.

Then, after the self-trim with target `E + 1 + ε`, every start vector gives
room to every group. The count is `∏ L_i`, the whole set (room fraction 1).
Without trim, `roomAll_count` gives `∏ roomStarts`, about
`∏ (1 - 2E_i/D_i)` of the vectors.

## Native model

Notation:

- `F = firingLogGain level`, `c = F - z₀`, `d = 8·(upper - lower)`.
- The measurement is the hypothesis `|ĉ - c| ≤ ε`.
- `selfShiftR ĉ d T = x - ⌊x/d⌋·d` with `x = ĉ - T`, and
  `selfStopR = ⌊x/d⌋ + 1`.

### Levels

- `dose_range`: with `7/100 ≤ upper ≤ 2/25` and `1/200 ≤ lower < upper`,
  one write can have exactly the doses in `(0, 3/5]`. There is no positive
  minimum dose, and a zero shift needs no write.
- `trim_levels`: keep `upper` and set `lower' = upper - t'/8`. For every
  `t' ∈ (0, d)`, `1/200 ≤ lower' < upper` and the dose is exactly `t'`. So
  one fractional write always realises the shift; several writes are never
  needed in this level box.

### Self-trim and window

- `native_self_trim`: assume `z₀ + d ≤ F`, `ε < T`, `T + ε ≤ d`. Then
  `t' ∈ [0, d)` and the phase is exactly `T + c - ĉ`, within `ε` of `T`.
  With exact real levels there is no rounding.
- **At the exact rest charge `1/10`:**
  - `native_self_window_iff`: the native window with error `E` (by
    `native_window_iff`, every start within `E` keeps the stop) holds for
    every measurement within `ε` iff `E + ε < T` and `T + ε + E ≤ d`.
  - `native_self_window_exists_iff`: some target works iff `2(E + ε) < d`.
    The explicit bound is **`ε < d/2 - E`**.
- **Over the rest-charge band `[1/10, 1/10 + 10⁻⁴]`:**
  - `native_self_needIs`: `1/8000 + E + ε < T` and `T + ε + E ≤ d` give
    `NeedIs` with need `selfStopR`.
  - `native_self_needIs_centred`: with `T = d/2`, the explicit bound is
    **`ε < d/2 - E - 1/8000`**.
  - `native_self_trained`: under that bound, a training record of `n`
    pulses writes exactly `min n m` normal doses.

### Measurement range

- `fireLevel_span`: a read at FIRE level `ℓ` fires at the rest charge iff
  `z ≥ firingLogGain ℓ` (`pulseFires_rest_iff`; `firingLogGain_lt` shows it
  increases with `ℓ`). Over `ℓ ∈ [19/20, 21/20]` the probed log-gain spans
  exactly `log(19/17) = log(0.95/0.85)`, between `2/19` and `2/17`.
- So a FIRE-level sweep covers a full period only when `d ≤ log(19/17)`.
  The nominal dose `1/20` is inside; the largest dose `3/5` of the box is
  not. For larger doses the cell must climb to within the sweep range first
  (the climb option above).

### The write at execution level

- `quiet_of_gap`: a port more than `1/8000` below its crossing does not fire
  for any rest charge in the band.
- `native_trim_write`:
  - **Setup:** a rested cell with parameters `θ'` (levels `upper`,
    `lower'`) in `PhysicalBox`, configured by `PortConfig`, receives one
    pulse.
  - **The write:** by `training_step_exists`, the pulse is silent and writes
    exactly `8·(upper - lower')`; no other port changes.
  - **The end state** is `RestState θ'` and also `RestState θ` for the
    normal parameters `θ`, as soon as `θ` and `θ'` have the same caps.
    `RestState` reads the parameters only through the caps. So normal
    training can resume with `θ`.
- `native_self_trim_write`: with `lower' = upper - t'/8`, the write adds
  exactly `t'`.
- `doseParameters_ready`: the explicit cells `doseParameters upper lower` of
  the native search (FIRE level 1) satisfy the box and configuration
  hypotheses, and two of them differing only in levels have the same caps.

The carry-over of `RestState` between the two parameter sets was not
blocked, so the write is proved at execution level, not assumed.

## Minimum write: rounding rules for tiny trims

The circuit has a minimum usable fractional dose `τ` (for example
`τ = k_min · D`, natively `τ = k_min · d`). The computed shift `t` is replaced
by a write `w` that is `0` or at least `τ`:

- **skip**: no write when `t < τ`;
- **raise**: write `τ` when `0 < t < τ` (equivalently, the target moves down
  by `τ - t`);
- **nearest**: below `τ`, write `0` if `2t ≤ τ` and `τ` otherwise.

### Guarded (`SelfTrimRound.lean`)

- **Phase after a different write.** `phaseOf_write_le` and
  `phaseOf_write_ge`: a write `w` instead of `t` moves the phase by exactly
  `t - w`, as long as it stays in `[1, D]`.
- **Any rule.**
  - `rule_phase`: if `w` is at most `α` below or `β` above `t`, the phase
    lies in `[T - ε - β, T + ε + α]`.
  - `rule_room`: window and anchor hold when `trainError + ε + β < T` and
    `T + ε + α + max(trainError, testError) ≤ D`.
- **The three rules.**
  - `rules_no_tiny`: each rule writes `0` or at least `τ`.
  - `skip_phase`: the phase lies in `[T - ε, T + ε + (τ - 1)]`, so
    `δ = ε + τ - 1`, upward only.
  - `raise_phase`: the phase lies in `[T - ε - (τ - 1), T + ε]`, downward
    only.
  - `near_phase`: the phase is within `ε + ⌊τ/2⌋` of `T`.
- **Skip rule, exact room requirement.**
  - `skip_room_iff`: assume `1 ≤ τ`, `T + ε + (τ - 1) ≤ D` and
    `2D ≤ thr`. Over every start at least one step below the threshold and
    every measurement within `ε`, window and anchor hold iff
    `trainError + ε < T` and
    `T + ε + (τ - 1) + max(trainError, testError) ≤ D`.
  - Both ends of the band are realised (`skip_top`, `skip_bottom`), so the
    bound is exact.
  - With equal errors `E` and the target `E + 1 + ε`, the requirement is
    `2(E + ε) + τ ≤ D`. This is sharper than `2(E + ε + τ) < D`. The
    nearest rule needs `2(E + ε + ⌊τ/2⌋) < D` (sufficient).
- `skip_copy_valid`: sufficient validity of the copy cell trimmed by the
  skip rule, with side conditions at the actual stop.
- `skip_roomAll_count`: under `2E + 2ε + τ ≤ D` (with `1 ≤ τ`) and the
  other hypotheses of `self_roomAll_count`, every start vector has room
  after the skip rule. The count is `∏ L_i`.
- **Target under `maxWrites`, `target_maxWrites_iff`.** A higher target
  lowers the stop. Some target in the window keeps
  `selfStop ≤ maxWrites` for every measurement within `ε` iff:
  - the window is non-empty: `trainError + max(trainError, testError) + 2ε < D`;
  - the highest target `D - ε - max(trainError, testError)` keeps the stop
    of the worst measurement `ĉ = c + ε` within `maxWrites`:
    `(c + ε - (D - ε - max)) / D + 1 ≤ maxWrites`.

### Native (`SelfTrimNativeRound.lean`)

- **Phase after a different write.** `native_write_shift`: a write `w`
  instead of `t` keeps the stop and moves the phase by exactly `t - w`, as
  long as it stays in `(0, d]`.
- **Any rule** with `t - α ≤ w ≤ t + β`:
  - `native_rule_phase`: the phase lies in `[T - ε - β, T + ε + α]`.
  - `native_rule_window` (exact rest charge): `E + ε + β < T` and
    `T + ε + α + E ≤ d` give the window.
  - `native_rule_needIs` (rest-charge band): the same with `1/8000` added on
    the low side gives `NeedIs`.
- `rules_realisable`: with `0 < τ < d`, every rule writes `0` or a dose in
  `[τ, d)`, which one pulse at levels `(upper, upper - w/8)` realises.
- **Skip rule.**
  - `native_skip_needIs`: the phase lies in `[T - ε, T + ε + τ]`, so
    `δ = ε + τ`, upward.
  - `native_skip_needIs_bound`: with `T = (d - τ)/2`, the explicit bound is
    **`ε + τ/2 < d/2 - E - 1/8000`** (without the `1/8000` at the exact rest
    charge, by `native_rule_window`).
- `native_raise_needIs`: the phase lies in `[T - ε - τ, T + ε]`.
- `native_near_needIs`: centred at `d/2`, the same bound
  `ε + τ/2 < d/2 - E - 1/8000`.
- With `τ = k_min · d` and `k_min = 1/16`, the bound is
  `ε < (15/32)·d - E - 1/8000`.

Not proved for rounding:

- The exactness (necessity) of the rounded bounds is proved only for the
  skip rule in the guarded model. The other rule bounds are sufficient.
- No native `maxWrites` variant is built: the native model has no write
  limit.
- `k_min` itself is a measured circuit quantity, taken as given.

## Not proved, assumed, out of scope

- **Measurement mechanism.**
  - Guarded: the swept read offset `b` is a hypothesis; `Cell` has no such
    field.
  - Native: the model has **no closed write gate**. A pulse that does not
    fire always writes `8·(upper - lower) > 0`, since `lower < upper` is
    required, and only a firing read writes nothing. The transistor cell
    has a write gate, used by the stage D test reads; the native model does
    not.
  - The native measurement is therefore the assumption `|ĉ - c| ≤ ε`. No
    native closed-gate read is modelled.
  - Remark (not proved): non-firing native reads below the crossing write
    whole normal doses. These do not change the phase modulo `d`
    (`trimShift_climb` in the guarded model), as long as they stay below the
    crossing.
- **How the cell computes `t'`.** The cell must compute `t'` from `ĉ`, and,
  for both with two writes, the greedy split from its own parameters. This
  computation is taken as given.
- **Native composition.** The trim pulse and the normal training are two
  runs: one with `θ'`, then one with `θ`, from the end state of the first.
  No single execution with a level change inside a run is built, and
  `stop_training_exists` and the other end-to-end run theorems are not
  re-instantiated for the trimmed state.
- **Native write precondition.** `native_trim_write` needs the port more
  than `1/8000` below its crossing, and its recovery variable in
  `[7/100, 1/10]` (from `training_step_exists`).
- **Out of scope:** the run-record premises of the layered recognition
  theorem (training separation, training and read calibration) for
  self-trimmed cascades, as in margin-trim.
- **No bridge between the models.** As in margin-trim, no theorem links the
  native cell to `Layered.Cell`.
- **Errors are given numbers.** `trainError`, `testError`, `E` and `ε` are
  taken as given; nothing is claimed about noise, circuits or campaigns.
