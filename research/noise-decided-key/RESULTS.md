# Single-cell test of a noise-decided write count: results (development, not preregistered)

4 December 2026. Plan, predictions and kill criteria: [PLAN.md](PLAN.md), committed and pushed (0920d018) before any
run of T1 to T3. Paper analysis: [NOTES.md](NOTES.md). All runs: `runs/`. Scripts: [`nd.py`](nd.py) (driver),
[`s0.py`](s0.py), [`t1sum.py`](t1sum.py), [`fit.py`](fit.py), [`t2sum.py`](t2sum.py), [`t3sum.py`](t3sum.py).

## Summary

- **The noise decides the count, as predicted.** One SKY130 cell (tt with mismatch, seed 56047, 27 °C, the
  repository's injected noise): the count goes from 4 to 5 writes over about ±100 µV of `vinit` around the noiseless
  step, smoothly. 180 runs, none failed, none undecided.
- **σ = 85 µV (95 % profile interval 67 to 114 µV), i.e. 0.063 write** with the two-read model. That is a little
  *above* the predicted range (0.01 to 0.05 write): the prediction on σ fails on the high side. A wider σ makes
  placement easier, not harder.
- **50 re-trainings at the fitted sweet spot:** count 4 in 20, count 5 in 30. P(k) = 0.40 (95 % Wilson 0.28 to
  0.54), min-entropy 0.74 bit (95 % interval 0.47 to 1.0). Predicted: P(k) between 0.3 and 0.7. Holds.
- **The k+1 result is stable; the k result is not.** Over 40 pulses with no leak, the 3 runs that took 5 writes never
  fell silent again (stored voltage within 0.27 mV). The 3 runs that took 4 writes each fell silent once more and
  took the missing write. Both as predicted: learning must be sealed after the key lesson.
- **(B) not tested.** With the leak on from the start, both T3b runs took 5 writes: the leak shifted the margin
  during the first pulses, so no k / k+1 pair formed. Kill criterion 5 could not be evaluated.
- **No kill criterion is met** (1 to 4). Criterion 5 is open.

## S0, calibration (noiseless)

Bisection on `vinit`, 7 pulses: the count is 4 up to 0.3896690 V and 5 from 0.3896699 V; `v_c` = 0.3896695 V
([`S0.json`](S0.json)). The dose is 1.343 to 1.344 mV. At 0.3896695 V itself the noiseless run gives `ssssFsF`: a
firing read moves the stored voltage by about 1 µV and the next read is silent. The k state has no reserve even
without noise. In the k branch the cell fires at the very end of the pulse (latency 0.94 to 1.00 time unit); in the
k+1 branch at 0.83 to 0.86.

## T1, the S-curve

20 noisy runs per point, N = 9 pulses, `FAKEPID` = 560470001 to 560470180.

| Δ = vinit − v_c | −120 | −80 | −40 | −20 | 0 | +20 | +40 | +80 | +120 µV |
|---|---|---|---|---|---|---|---|---|---|
| count 4 | 19 | 17 | 9 | 10 | 8 | 4 | 4 | 1 | 1 |
| count 5 | 1 | 3 | 11 | 10 | 12 | 16 | 16 | 19 | 19 |

Fit ([`FIT_t1.json`](FIT_t1.json)):
- two-read model P(4) = Φ((x0 − Δ)/σ)²: x0 = +23 µV, σ = 85 µV (67 to 114), log-likelihood −83.61; sweet spot
  Δ* = −23 µV;
- one-read model Φ((x0 − Δ)/σ): σ = 69 µV (54 to 92), log-likelihood −83.40.

The two shapes cannot be told apart with 180 runs. The tails are wide: 1 run in 20 still changes at ±120 µV
(0.09 write).

Kill criteria 1 (noise does not decide) and 2 (σ below 0.005 write): not met.

## T2, entropy across re-trainings

50 noisy runs at `vinit` = 0.3896461 V (Δ* = −23.3 µV), `FAKEPID` = 560471001 to 560471050
([`T2.json`](T2.json)): count 4 in 20, count 5 in 30, none undecided. P(4) = 0.40 (0.28 to 0.54), min-entropy
0.74 bit (0.47 to 1.0). Kill criterion 3 (upper end below 0.5 bit): not met.

As stated in the plan, the correlation between successive re-trainings cannot be measured here: each run is its own
simulation with its own noise draw.

## T3, stability

[`T3.json`](T3.json).

**Departure from the plan: the noise does not repeat when the run is longer.** With the same `FAKEPID` and N = 40
instead of 9, none of the 6 runs repeated its T2 prefix; the noise sequence depends on the length of the run. As
the plan provides, each run is treated as a new draw and classified by its own count.

**T3a, 40 pulses, no leak.**

| Run | Count | Word | Silent reads after the first FF | Stored voltage, range after the first FF |
|---|---|---|---|---|
| t3a_r02 | 5 | `ssssFsFFFF…` | 0 | 0.25 mV |
| t3a_r03 | 5 | `sssssFFFFF…` | 0 | 0.23 mV |
| t3a_r08 | 5 | `ssssFsFFFF…` | 0 | 0.27 mV |
| t3a_r00 | 4 | `ssssFFFFsF…` | 1 | 1.45 mV |
| t3a_r01 | 4 | `ssssFFFFFsF…` | 1 | 1.50 mV |
| t3a_r05 | 4 | `ssssFFsFFF…` | 1 | 1.61 mV |

- k+1 runs: no silent read and at most 0.27 mV of noise on the stored voltage. Kill criterion 4: not met.
- k runs: each took its fifth write later (after 2 to 4 more fires), then held. The predicted zero reserve.

**T3b, 150 pulses with leak (`rlk=1e11`).** Both runs took 5 writes in their first lesson, so no k / k+1 pair formed.
The leak, on from t = 0, lowers the margin during the first pulses. Both then maintain themselves: a silent read and
a write every 22 to 26 pulses, at nearly the same pulses in both runs (19/20, 45/42, 67/67, 89/89, 113/110,
137/132), with the stored voltage swinging over about 1.5 mV (one dose). The phase of maintenance is set by the leak
and drifts by a few pulses through noise. This is consistent with the contraction argument of NOTES.md section 6,
but it does not test it, since it lacks a k run. Kill criterion 5: **not evaluable**.

A test of (B) would need the leak to start after the key lesson, or `vinit` recalibrated with the leak on. Both are
changes to the plan and are left to the owner.

## What this shows, and what it does not

Shown, in transistor-level simulation of one cell under the repository's injected noise: a write count decided by
noise, smoothly; a placement width of about ±1σ = ±85 µV for a min-entropy of 0.5 bit or more; 0.74 bit measured
at the sweet spot; a frozen k+1 result; a k result that does not hold under further reads.

Not shown:
- **the physical σ:** the injected noise is about 4 times the device model in rms. With σ divided by 2 to 4 the
  window shrinks in proportion;
- temperature, supply or corner; a placement loop; the correlation between re-trainings; any attack;
- a network: one cell, one mismatch sample;
- (B).

## Checks asked by the kernel-R audit session (added 4 December 2026, about 20:40 UTC)

- **Is the extra write a systematic offset, as in the network's phase 2?** No. This is one cell with no routing; the
  noiseless step is at `v_c` (S0), so every Δ < 0 point gives 4 writes without noise, and every Δ > 0 point gives 5.
  With noise both outcomes appear on both sides of `v_c`, in both directions (Δ = −120 µV: 1 run of 20 with 5;
  Δ = +120 µV: 1 of 20 with 4).
- **Same `FAKEPID`, same run: identical noise.** T1's run at Δ = −40 µV, `FAKEPID` 560470003, replayed: the result file
  is byte-identical (`runs/t1rep_d-40_r00.csv`). Distinct `FAKEPID`s at one Δ give both outcomes (T1, T2). With a
  different number of pulses the same `FAKEPID` does not repeat the noise (T3).
- **Trim resolution.** σ = 85 µV is about the smallest fractional write validated so far (1/16 of a dose, about
  84 µV). The ±1σ placement window for 0.5 bit is therefore about two such steps; a min-entropy near 0.9 bit
  (±0.07σ, about ±6 µV) is far below that resolution. On a chip the temperature moves the crossing by much more, so a
  placement loop at keying time is needed.

## Added analysis (not in the plan): does a firing read reveal the outcome? (4 December 2026, about 20:55 UTC)

Asked by the learned-rekeying coordinator while weighing a "read-destructive key" built on the asymmetric freeze.
A firing read writes nothing. Over T1 and T2, the latency of every firing read after the lesson's end:
- count 4 (k): 433 reads, median 0.979 time unit, range 0.813 to 1.0015, sd 0.042. The low tail comes from runs
  that later took their fifth write within the 9 pulses;
- count 5 (k+1): 519 reads, median 0.836, range 0.812 to 0.864, sd 0.009.

The medians are 0.14 time unit apart, about 16 times the k+1 spread. So **one non-writing read reveals the outcome
through its latency.** A key built on the freeze cannot be read-proof against anyone who can drive a read and watch
its timing. At most it can be read-evident, behind a read path that outside pins cannot drive, and that is an
architectural choice, not a property of the learning rule.

## Added analysis (not in the plan): the deciding noise is already visible one read earlier (4 December 2026, 21:05 UTC)

The read just before the decisive one (pulse index 3, always silent) records `vq_min`, the lowest point of the charge
node. Over T1 and T2 (230 runs), `vq_min` of that read rises with Δ by 15.0 µV per µV of `vinit`, and its residual
around that line has sd 1.26 mV, i.e. **84 µV in `vinit` units, the same size as σ (85 µV)**. That residual predicts
the outcome. Within each Δ, the runs whose residual is below the median take count 4 more often: at the sweet spot
(T2, 50 runs) P(4) = 0.6 with a low residual against 0.2 with a high one; at Δ = −40 µV, 0.7 against 0.2.

Reading: the noise that decides is slow, correlated over at least one period (440 µs). It is mostly the integrator's
low-frequency noise on the stored voltage, not the comparator's noise at the instant of decision. Two consequences:
- min-entropy must be counted against an observer of the analog trace of the previous reads, not only of the
  outcome; such an observer predicts the bit better than chance;
- the injected model overstates exactly this low-frequency part (flicker and folding, factor study). So the physical
  σ relevant here may be smaller than the injected one by more than the factor 4 in rms.

## Added analysis (not in the plan): a converted k is an honest k+1 (4 December 2026, about 21:20 UTC)

The learned-rekeying coordinator's kill check for a "toss-once coin": can a k outcome that further learning reads
converted to k+1 be told apart from an honest k+1? From T3a (no new run), after each run's last write:

| Run | Origin | Writes | Fire latency after the last write, median (sd) | `vmem1`, median |
|---|---|---|---|---|
| t3a_r00 | k, converted | 5 | 0.8300 (0.0083) | 0.38355 V |
| t3a_r01 | k, converted | 5 | 0.8242 (0.0057) | 0.38343 V |
| t3a_r05 | k, converted | 5 | 0.8245 (0.0070) | 0.38346 V |
| t3a_r02 | honest k+1 | 5 | 0.8253 (0.0064) | 0.38345 V |
| t3a_r03 | honest k+1 | 5 | 0.8300 (0.0071) | 0.38349 V |
| t3a_r08 | honest k+1 | 5 | 0.8350 (0.0076) | 0.38353 V |

The two groups overlap completely in latency and stored voltage. **Whoever can drive learning reads after a toss can
turn a k into a k+1 with no trace.** A single-cell coin is therefore biasable at will towards k+1 by the operator,
and a dose ledger cannot see it.

## Added analysis (not in the plan): is the zero-reserve state memoryless? (4 December 2026, about 21:30 UTC)

For a "race" coin, the k state after the first fire is read as a coin still in the air: each further learning read
either fires (state unchanged) or is silent and lands it (one write, irreversible). If the landing is memoryless,
the hazard (probability of landing at read j, given no landing before) is the same at every j. From the runs that
entered that state (first fire after exactly 4 writes), reads after the first fire:

| Runs | Entries | Hazard at j = 1, 2, 3, 4 (landed / at risk) | Pooled |
|---|---|---|---|
| T2, one placement | 27 | 0.26 (7/27), 0.20 (4/20), 0.12 (2/16), 0.29 (4/14) | 0.22 |
| T1, all nine placements | 95 | 0.23 (22/95), 0.10 (7/73), 0.14 (9/66), 0.11 (6/57) | 0.15 |

- At one placement (T2) the hazard is compatible with a constant (expected landings 6.0, 4.4, 3.5, 3.1 against 7, 4,
  2, 4). The numbers are small.
- Pooled over placements (T1) it falls after the first read. That is expected from mixing cells with different
  margins (the ones with more margin survive longer), and also what slow noise would do: a cell that survived its
  first read is more likely in a favourable slow-noise excursion. These data cannot separate the two.
- So memorylessness is **not refuted, not established**. A dedicated test needs long in-air sequences at one
  placement, with the read spacing varied against the noise correlation time.

## Added analysis (not in the plan): placement in probability units, abstract Monte Carlo (4 December 2026, 21:40 UTC)

No circuit: [`race_mc.py`](race_mc.py), white Gaussian noise, 4000 placements per row. Each cell approaches from
1σ below threshold in fine writes d; it stops at the first block of n non-writing reads with at least m fires
(target firing probability f = m/n = 0.8, landing hazard 0.2). Two cells then race; the cell whose noise is 10 %
smaller or larger stands for a fabrication mismatch.

| d/σ | n | σ_B/σ_A | hazard at stop (A, B) | P(A first, decisive) | tie share |
|---|---|---|---|---|---|
| 1/8 | 100 | 0.9 / 1.0 / 1.1 | 0.20, 0.20 | 0.506 / 0.502 / 0.496 | 0.11 |
| 1/32 | 100 | 0.9 / 1.0 / 1.1 | 0.24, 0.24 | 0.504 / 0.501 / 0.496 | 0.13 |
| 1/64 | 100 | 0.9 / 1.0 / 1.1 | 0.25, 0.25 | 0.503 / 0.500 / 0.496 | 0.14 |
| 1/64 | 20 | 0.9 / 1.0 / 1.1 | 0.38, 0.38 | 0.505 / 0.500 / 0.497 | 0.23 |

The same mismatch with placement in voltage units, at the same mean hazard: 0.541 and 0.467.

- With a 10 % noise mismatch, placement in probability units leaves a race bias of at most about 0.6 %, against
  about 4 % for placement in voltage units: **about 7 times smaller**. This is the coordinator's prediction that the
  σ-dependence falls to a logarithmic one.
- The one-sided stop overshoots its target (the "winner's curse"): the hazard at stop is 0.20 to 0.38 instead of
  0.2, and the overshoot grows with smaller d and smaller n. It is the same for both cells, so it does not bias the
  race, but it raises the tie share.
- Not modelled: slow noise (correlated reads), the holder's choice of the start point within d, a real counter, the
  AND cell's errors. White noise only.

## Added analysis (not in the plan): second abstract Monte Carlo, and the read-to-read correlation (4 December 2026, 21:50 UTC)

[`race_mc2.py`](race_mc2.py): about 6000 races per row, races simulated read by read, 95 % binomial intervals
(±0.013 to ±0.014 on P).

- **Noise mismatch (σ_B/σ_A = 0.9, 1.0, 1.1), white noise, random start offsets:** P(A first | decisive) from
  0.492 to 0.507, every row within its interval of 0.5. Upper bound on the bias at 95 %: about 2 % (|P − 0.5| plus
  the interval). The 0.6 % of the first Monte Carlo is not resolved at this sample size.
- **Adversarial start offsets** (grid 0, d/3, 2d/3 for each cell, worst pair kept): worst P = 0.513 ± 0.014 (d = σ/32)
  and 0.511 ± 0.013 (d = σ/8), with σ_B/σ_A = 1.0 or 1.1. Not resolved from 0.5 either; bound about 2.5 %.
- **Ties against n** (d = σ/32): 21 % at n = 20, 14 % at n = 100, 12 % at n = 400.
- **AR(1) slow noise, same correlation in both cells** (ρ = 0.3, 0.6, 0.9 between consecutive reads): P from 0.484
  to 0.518, at most about 1.6 % from 0.5.
- **AR(1) with different correlations in the two cells (ρ = 0.3 against 0.6, or 0.6 against 0.9): P = 0.535 to 0.570,
  well resolved.** A difference in noise correlation time between the two cells biases the race by 4 to 7 %. The
  placement in probability units does not cancel it.

**The correlation measured in T1 and T2** (residuals of `vq_min` of the silent reads 0 to 3, around their trend
with Δ, 230 runs): 0.53, 0.57 and 0.53 between consecutive reads, and still 0.48 between reads 0 and 3. That is not
an AR(1) decay (0.53³ ≈ 0.15): about half of the noise variance is quasi-static over a run of a few ms (the injected
flicker starts at 100 Hz). Consequences:
- self-placement absorbs that half (the cell is placed against threshold plus the current slow offset), so only the
  faster half decides the outcome;
- across generations on one chip, the slow half would correlate successive outcomes;
- for a race, the two cells' slow noises must have the same spectrum, or the read spacing must exceed their
  correlation time. In this injected model that time is longer than the 440 µs read period.

## Added analysis (not in the plan): a common share of the slow noise (4 December 2026, about 21:45 UTC)

Abstract model, no circuit: [`race_common.py`](race_common.py) and [`race_split.py`](race_split.py), 20,000 races
per row, parallel placement (block stop, n = 100, f = 0.8, d = σ/32). Local slow noises differ (AR(1), ρ_A = 0.3,
ρ_B = 0.6). A component C (AR(1), ρ_C) takes a fraction c of each branch's variance, with the total kept constant.

| C | c | P(A first, decisive) | ties | decisive |
|---|---|---|---|---|
| none | 0 | 0.525 ± 0.007 | 12 % | 88 % |
| common, ρ_C = 0.6 | 0.25 / 0.5 / 0.75 / 0.9 | 0.517 / 0.516 / 0.508 / 0.505 | 18 / 26 / 40 / 56 % | 82 / 74 / 60 / 44 % |
| common, ρ_C = 0.9 | 0.25 / 0.5 / 0.75 / 0.9 | 0.528 / 0.528 / 0.533 / 0.520 | 18 / 27 / 37 / 50 % | |
| independent copies, ρ_C = 0.6 (owner's control) | 0.5 / 0.9 | 0.514 ± 0.007 / 0.509 ± 0.007 | 12 / 12.5 % | 88 / 87.5 % |
| control: equal local ρ (0.6, 0.6), common C | 0 / 0.5 | 0.500 / 0.501 | 13 / 27 % | |

- Sharing a slow source with the same time scale lowers the bias, but mostly by turning decisions into ties; a much
  slower common source does not lower it at all.
- Giving A and B **independent** copies of that component (same variance and correlation, only the synchronisation
  removed) keeps the bias as low as with the shared source (0.509 against 0.506 at c = 0.9) while the ties fall back
  from 55 % to 12.5 %. What balances the race is that the two noises resemble each other, not that they move
  together. The residual 0.9 point at c = 0.9 is about two standard errors.
- This is why a shared integrator is set aside for now: it would pay in ties for a benefit that similar but
  independent noise spectra give without that cost.

## Race-order test: R keeps "same read" against "one before the other", winner included (4 December 2026)

Plan committed before any noisy run ([order/PLAN_ORDER.md](order/PLAN_ORDER.md), 93822a08); full report
[order/RESULTS_ORDER.md](order/RESULTS_ORDER.md). With A and B landed in both histories, a blind verifier using only
the reads allowed after the freeze classed 17 of 17 natural ties and 21 of 21 late losers (winner included)
correctly; 39 of 40 runs overall (run 339, an incomplete race, read as "intermediate"). Without the two runs re-run
after a tooling defect (302, 304): 16 of 16 and 20 of 20. One mismatch sample, injected noise, ideal router.

## T4: surviving the first read lowers the probability of landing afterwards (4–5 December 2026)

Plan committed before the runs ([PLAN_T4.md](PLAN_T4.md), da85c46a); report [RESULTS_T4.md](RESULTS_T4.md). The
hazard at the first read after entering the in-air state is about three times the mean hazard of the following reads:
r = 3.32 (95 % bootstrap 2.07–5.12) at 440 µs, 2.72 (1.18–5.29) at 1320 µs; a constant hazard is refuted in both arms.
This is about when a cell lands, not about who wins a race.
