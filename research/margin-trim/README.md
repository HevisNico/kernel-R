# Margin window and trim for one training group

Lean 4.35.0, core library only (no Mathlib), built like
`research/learned-coincidence`. Run `./check.sh` from a clean checkout: it
builds the six learned-coincidence modules this study imports, then
`MarginWindow.lean`, `MarginBridge.lean` and `MarginCellTrim.lean` with
warnings as errors, then `MarginAudit.lean`, which fails if any constant of
the three study modules uses
an axiom other than `propext`, `Classical.choice`, `Quot.sound`, and prints
`#print axioms` for the main theorems. The output of the last run is in
`check-output.txt`. No `sorry`, no `admit`, no new axiom.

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
  `window_all_near_iff`: when the band is non-empty (`D` even or `δ > 0`),
  every phase in the band has a window iff `2(E + δ) < D`, so that bound is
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
  valid node whose trimmed cell is valid is still a valid node
  (`Node.Valid`, the per-node part of `Cascade.Valid`). This study does not
  re-check the training or read calibration premises of the layered
  recognition theorem for trimmed cells.

## Assumed, not proved

- Nothing about how phases are distributed. The counting theorems count
  phases; the reading "uniformly spread phases give the fraction
  `∏ (D_i - 2E_i) / D_i`" assumes the uniform, independent spread measured
  post hoc on campaign v6. It is not proved here.
- The trim of `MarginWindow.lean` needs `s0 + D ≤ threshold`; the explicit
  trim of `MarginCellTrim.lean` needs only `s0 + target ≤ threshold`, which
  is necessary.
- The trim is exact. Imprecise trims are covered only at the window level
  (`Near`), not at `Cell` level.
- Whether a trimmed cell's training trace and read calibration hold is not
  addressed: the trim is a change of the `Cell` record, not of a circuit.
- Nothing is claimed about circuits, noise or campaigns beyond the
  statements above. `trainError` and `testError` are taken as given numbers.
