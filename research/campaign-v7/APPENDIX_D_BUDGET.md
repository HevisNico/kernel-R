# Appendix D. The proof budget (DRAFT)

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). This is the model–circuit link v7 tests. The
theorems are those of the self-trim study (`research/self-trim/README.md` on branch `research/self-trim-lean`), which
builds on `research/margin-trim`.

## D.1 The measured quantities

Measured in the rehearsal, under the injected noise, fixed before the draw, each with its source (file and commit):

| Quantity | Meaning | Value | Source |
|---|---|---|---|
| ε_probe | bisection resolution of the crossing (ln units) | ⟨P-1a⟩ | |
| ε_write | difference between the commanded and the obtained fractional dose, from internal voltages | ⟨P-1b⟩ | |
| ε_dose | error of the dose estimate d̂, propagated into t | ⟨P-1c⟩ | |
| ε_reset | reproducibility of reset and preset after the calibration session | ⟨P-1d⟩ | |
| ε_noise | spread of the crossing under the injected noise | ⟨P-1e⟩ | |
| **ε** | the total, by a rule fixed before the measurement ⟨P-1f: sum or other⟩ | ⟨P-1⟩ | |
| **τ_min** | the smallest fractional dose the write path realises within ε_write | ⟨P-2⟩ | |

Each is reported per gate type (copy, both, either) and per layer [OPEN D-8: what "per group" means here].

## D.2 The conditions checked

On the measured values, for every cell of every drawn network, in both arms (the control arm's values say what the
trim would have needed), and reported:
- **Guarded** (skip rule, exact; `skip_room_iff`): `2(E + ε) + τ ≤ D` with equal errors E, target `E + 1 + ε`; in
  general `trainError + ε < T` and `T + ε + (τ − 1) + max(trainError, testError) ≤ D`. For a both cell trimmed by one
  group write, the rounding adds one unit (`self_both_group_window`) [OPEN D-9].
- **Native** (skip rule, rest-charge band; `native_skip_needIs_bound`): `ε + τ/2 < d/2 − E − 1/8000`, target
  `(d − τ)/2`.
- Units: E and D in the guarded integer scale of each cell's sealed Lean record; d, ε, τ in ln units. The conversion
  is ⟨P-14⟩.

## D.3 What the budget does and does not decide

- It is **reported**, not a gate: a network run counts whether or not its cells meet the conditions. A held trajectory
  on a cell outside its condition, or a failure on a cell inside it, is listed.
- The theorems assume an exact dose step D, a read that writes nothing, a measurement within ε of the crossing, and
  the precondition that the start is at least one step below the threshold; the rehearsal checks each on the deck.
- The run-record premises of the layered recognition theorem for trimmed cascades are out of scope of the theorems;
  they are checked on each run, as in v6.
