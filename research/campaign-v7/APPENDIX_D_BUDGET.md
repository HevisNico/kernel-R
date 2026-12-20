# Appendix D. The proof budget [SET (DRAFT)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). This is the model–circuit link v7 tests. The
theorems are those of the self-trim study (`research/self-trim/README.md` on branch `research/self-trim-lean`), which
builds on `research/margin-trim`.

## D.1 The measured quantities

Measured in the rehearsal on the frozen code, under the injected noise, written into the completed text with their
sources (file and commit). Units: steps (one nominal dose = 1), unless stated.

| Quantity | Meaning | Value | Source |
|---|---|---|---|
| ε_probe | bisection resolution of the crossing in log amplitude, converted to steps | ⟨P-1a⟩ | [SET source: file and commit] |
| ε_interp | error of the interpolated fractional stop s* (A.3) | ⟨P-1b⟩ | [SET source: file and commit] |
| ε_write | difference between the commanded and the obtained fractional dose (dose(k) law), from internal voltages | ⟨P-1c⟩ | [SET source: file and commit] |
| ε_reset | return to the preset after the calibration session | **the constant 0**: the calibration is a separate simulator session (A.3) | the code |
| ε_noise | spread of the crossing under the calibration noise | ⟨P-1e⟩ | [SET source: file and commit] |
| **ε** | the total, by a rule fixed before the measurement ⟨P-1f: sum or other⟩ | ⟨P-1⟩ | [SET source: file and commit] |
| **τ_min** | the smallest fractional dose the write path realises within ε_write | ⟨P-2⟩ | [SET source: file and commit] |
| η_K3 | error of the replayed trim write under one round's noise (D.4); stated in steps, and converted per port to mV (stored voltage) inside the fit; both recorded | ⟨P-26⟩ | [SET source: file and commit] |

**Granularity**: each quantity is measured **per read group of each cell**, and summarised (maximum, and
distribution) **per gate type** (copy, both, either) and **per layer**.

## D.2 The conditions checked

At the target T = (step − τ_min)/2 (A.5), on the measured values, for every read group of every cell of every drawn
network, in both arms (the sham arm's values say what the trim would have needed), and reported:
- **Guarded** (skip rule; `rule_room` with the skip rule's under-write α = τ − 1): window and anchor hold when
  `trainError + ε < T` and `T + ε + (τ − 1) + max(trainError, testError) ≤ D`; with equal errors E and this target,
  `2(E + ε) + τ < D`. (`skip_room_iff` gives the exact `2(E + ε) + τ ≤ D` at the target E + 1 + ε; the chosen
  centred target costs at most one unit.)
- **Both cells, one group write** (`self_both_group_window`): the rounding adds one unit, so
  `T + ε + (τ − 1) + 1 + max(trainError, testError) ≤ D` with D = 2·dose; with equal errors, `2(E + ε) + τ + 1 < D`.
- **Native** (skip rule, rest-charge band; `native_skip_needIs_bound`): `ε + τ/2 < d/2 − E − 1/8000`, at exactly the
  chosen target `(d − τ)/2`.
- **Units and sources, per read group.**
  - Guarded form: E and D in the integer scale of each cell's sealed Lean record, with the **K0 errors**; ε and τ
    converted from steps by ⟨P-14⟩.
  - Native form, in ln units: **d** is the port's nominal dose from the sealed Lean record; **E** is the cell's sealed
    error bound with the **K3 errors**, max(trainError, testError), from the same record; ε and τ from steps.
  - The step → native conversion uses P-14 in both forms. **P-14 carries two numbers**: score_per_step, either
    "dose" (one step equals the group's nominal dose D) or a number; and ln_per_score.
  - Cross-check: in the native model a read fires at the rest charge iff the stored log-gain reaches the firing
    log-gain (`pulseFires_rest_iff`), so a shift of ln(crossing) is a shift of log-gain. The calibration's local dose
    ln(X_{n−1}/X_n) (A.3) is therefore d measured directly in ln units; it is reported beside the converted d, and a
    difference beyond ε is listed. The sealed record stays the source used in the condition.

## D.3 What the budget does and does not decide

- It is **reported**, not a gate: a network run counts whether or not its cells meet the conditions. A held trajectory
  on a cell outside its condition, or a failure on a cell inside it, is listed.
- The theorems assume an exact dose step, a read that writes nothing, a measurement within ε of the crossing, and the
  precondition that the start is at least one step below the threshold; the rehearsal checks each on the deck.
- The run-record premises of the layered recognition theorem for trimmed cascades are out of scope of the theorems;
  they are checked on each run, as in v6.

## D.4 The trim write under noise

The sealed trim commands are replayed in every run (A.7); in each noisy round the trim write sees that round's noise, which
the calibration did not see.
- **First option**: the sealed K3 error budget of each trimmed cell includes an explicit term η_K3 for this write
  error, measured in the rehearsal (D.1), added to the K3 allowance in the gate that decides room_K3.
- **Fallback**: the rehearsal shows the term negligible by a criterion fixed now ⟨P-27: criterion, e.g. η_K3 below a
  stated fraction of the smallest K3 slack observed⟩, and no term is added.
- Which applies is decided from the rehearsal and written in the completed text before the announce commit:
  [SET first option or fallback, from the rehearsal]. The frozen code holds the term as a parameter (zero under the
  fallback).
