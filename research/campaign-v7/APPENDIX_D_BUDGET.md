# Appendix D. The proof budget [SET (completed text)]

Part of the campaign-v7 draft preregistration (`PREDICTION.md`). This is the model–circuit link v7 tests. The
theorems are those of the self-trim study (`research/self-trim/README.md` on branch `research/self-trim-lean`), which
builds on `research/margin-trim`.

## D.1 The measured quantities

Measured in the rehearsal on the frozen code, under the injected noise, written into the completed text with their
sources (file and commit). Units: steps (one nominal dose = 1), unless stated.

| Quantity | Meaning | Value | Source |
|---|---|---|---|
| ε_probe | bisection resolution of the crossing in log amplitude, converted to steps | ⟨P-1a: 0.00155 max, 0.00147 median; half the final bisection bracket in ln X over the group's last local dose; 61 crossings, 15 groups⟩ | [SET the rehearsal's calibration record, 3 seeds; record commit a0beee94] |
| ε_interp | error of the interpolated fractional stop s* (A.3) | ⟨P-1b: 0.0177 max, 0.0034 median; a model bound, not ground truth: with curvature c = abs(d_n − d_{n−1}), linear interpolation over one step errs by at most c/(8·d_n); 30 groups with n ≥ 2; no dense re-probe was run⟩ | [SET the rehearsal's calibration plus 4 extra calibrations of seed 75839 (uncommitted harness)] |
| ε_write | difference between the commanded and the obtained fractional dose (dose(k) law), from internal voltages | ⟨P-1c: 0.025 max, 0.0019 median; realised against commanded dose, realised = the trim slot's stored-voltage change over the port's first nominal-write change⟩ | [SET 15 stage-D trim writes (k 0.096–0.99) and 6 sweep writes at k = 1/64, 1/32, 1/16 under noise seed 758399 (uncommitted harness)] |
| ε_reset | return to the preset after the calibration session | **the constant 0**: the calibration is a separate simulator session (A.3) | the code |
| ε_noise | spread of the crossing under the calibration noise | ⟨P-1e: 0.119 max, 0.081 median; the spread (max − min) of s* per read group over 5 calibrations of seed 75839, noise seeds 758394–758398; c3_0 group 0 has n = 2 in the rehearsal and n = 3 under the 4 other seeds⟩ | [SET the rehearsal's calibration and 4 extra calibrations (uncommitted harness)] |
| **ε** | the total, by a rule fixed before the measurement ⟨P-1f: the sum of the component maxima, decided by the owner (conservative; RSS would give 0.12289)⟩ | ⟨P-1: 0.16325 steps (= 653/4000)⟩ | [SET the sum of P-1a, b, c, e; P-1d = 0] |
| **τ_min** | the smallest fractional dose the write path realises within ε_write | ⟨P-2: 1/64 measured, so the campaign value is max(1/64, 1/64) = 1/64; every sweep write at k = 1/64, 1/32 and 1/16 was within ε_write; at 1/64 the copy cell realises 0.0073 step for 0.0156 commanded, its offset B being clamped to 0⟩ | [SET the k sweep on c2_0 port 2 (either) and c3_0 port 1 (copy), noise seed 758399 (uncommitted harness)] |
| η_K3 | error of the replayed trim write under one round's noise (D.4); stated in steps, and converted per port to mV (stored voltage) inside the fit; both recorded | ⟨P-26: 0.048 step max, 0.009 median; 0.129 mV max, 0.024 mV median; the replayed trim's stored voltage in N1–N3 against stage D, over every trimmed port (63 comparisons)⟩ | [SET the rehearsal's records, record commit a0beee94] |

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
    converted from steps by ⟨P-14: score_per_step = "dose" (exact per group); ln_per_score = 1.149e-5, the median of d_ln / D_score over 15 groups (d_ln the last local dose, D_score the sealed K0 dose), range 1.7e-6 to 1.44e-5 with one outlier, so this single number is a rough conversion⟩.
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
- **Fallback**: the rehearsal shows the term negligible by a criterion fixed now ⟨P-27: not used,
  the first option was taken⟩, and no term is added.
- Which applies is decided from the rehearsal and written in the completed text before the announce commit:
  [SET the first option: an explicit η_K3 term, in steps, converted per port to mV by the code]. The frozen code holds the term as a parameter (zero under the
  fallback).
