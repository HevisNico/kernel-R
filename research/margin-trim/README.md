# Margin window and trim for one training group

Lean 4.35.0, core library only (no Mathlib), built like
`research/learned-coincidence`. Run `./check.sh` from a clean checkout: it
builds the six learned-coincidence modules this study imports, then
`MarginWindow.lean` and `MarginBridge.lean` with warnings as errors, then
`MarginAudit.lean`, which fails if any constant of the two study modules uses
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

## Assumed, not proved

- Nothing about how phases are distributed. The counting theorems count
  phases; the reading "uniformly spread phases give the fraction
  `∏ (D_i - 2E_i) / D_i`" assumes the uniform, independent spread measured
  post hoc on campaign v6. It is not proved here.
- The trim is proved for the abstract affine group (raise `s0` by `t`). It is
  not restated as a change of a `Cell` field. In a `Cell`, raising
  `initialGain` or `help` also changes other clauses: the rail clause, and
  silent masks (for `both`, raising `initialGain a` raises the single-port
  score of port `a`; raising `help` raises every silent score). Those
  effects are not analysed.
- The trim needs `s0 + D ≤ threshold` (at least one full step below the
  threshold before trimming); without it the trimmed group may start at or
  above the threshold (stop `0`), which `Cell.Valid` rejects.
- Nothing is claimed about circuits, noise or campaigns beyond the
  statements above. `trainError` and `testError` are taken as given numbers.
