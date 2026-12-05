# Single-cell test of a noise-decided write count: plan, predictions and kill criteria

Development, not preregistered. Written on 4 December 2026 and committed and pushed **before any run of T1 to T3**.
The owner gave his go for the test, the push and these criteria on 4 December 2026. The analysis behind it is
[NOTES.md](NOTES.md). The only run made before this commit was one noiseless timing run of 8 pulses on the nominal
`vinit` (53 s; count 4, then fires with latency 0.97).

## Tool and cell

- [`../circuit/run.py`](../circuit/run.py) in `refresh` mode: one period at rest, then N pulses on port 1. Every pulse
  is a read; a silent read writes one dose (about 1.344 mV on `vmem1`), a firing read writes nothing.
- Section `tt_mm`, mismatch seed **56047** (reserved for this session), 27 °C, the deck's solver options unchanged.
- Noise: `nz=1`, the repository's injected model (`noise.json`). Each noisy run is made reproducible with the
  repository's `getpid()` shim ([`../circuit/repetition/fakepid.c`](../circuit/repetition/fakepid.c)), with
  `FAKEPID = 560470000 + j`. j = 1 to 180 for T1, 1001 to 1050 for T2. T3 reuses T2's values. No other session uses
  this range.
- **Knob:** `vinit`, the preset of the stored voltage. It moves the starting memory, and so the margin after k
  writes, without changing the dose or the fire threshold.
- **Lesson rule:** the network ends a lesson after two consecutive FIRE reads; the cell deck does not. The count of a
  run is therefore read *post hoc*: the number of silent pulses before the first pair of consecutive fires. Later
  pulses cannot change earlier ones. A run with no such pair in its N pulses is "undecided" and reported.

## S0, calibration (noiseless, not a test)

Bisection on `vinit`, noiseless, N = 7, between the nominal 0.3895 V and 0.3895 V + 1.344 mV, to find `v_c`: the
value where the noiseless count steps from k to k+1, to 1 µV. Below `v_c` the cell fires after k writes.

## T1, the S-curve

- 9 values `vinit = v_c + Δ`, Δ = −120, −80, −40, −20, 0, +20, +40, +80, +120 µV; 20 noisy runs each, N = 9.
- Fit, by maximum likelihood on the 180 counts: P(count = k) = Φ((x0 − Δ)/σ)², with x0 and σ free (σ in µV of
  `vmem`, converted to writes by the measured dose). Also fit the one-read model Φ((x0 − Δ)/σ) and report both
  log-likelihoods (the shape is reported, not a kill criterion).
- **Prediction:** the transition is smooth, with σ between 0.01 and 0.05 write (13 to 67 µV), from phase 1's word
  changes (NOTES.md, section 1).

## T2, entropy across re-trainings

- 50 noisy runs at `vinit = v_c + Δ*`, where Δ* is T1's fitted sweet spot (P(k) = 1/2), N = 9.
- Report P̂(k), its 95 % Wilson interval, and the min-entropy with its interval.
- **Prediction:** P̂(k) between 0.3 and 0.7, so a min-entropy above 0.5 bit.
- **Not measurable here:** the correlation between successive re-trainings. Each run is a separate simulation with
  its own noise draw, so flicker cannot carry over from one to the next. On silicon it would.

## T3, stability of the result

- **T3a, further reads, no leak.** Up to 3 T2 runs of each outcome (k and k+1), rerun with the same `FAKEPID` and
  N = 40. First check that the first 9 pulses repeat T2's run (same count; `vmem1` within 1 µV); if not, say so and
  treat the run as a new draw.
  - **Predictions:** the k+1 runs never fall silent again after their first pair of fires (a dose of reserve); every k
    run falls silent at least once more and takes the missing write (no reserve; NOTES.md, section 5).
- **T3b, leak and self-maintenance.** One pair (one k run, one k+1 run from T2), same `FAKEPID`, N = 150,
  `rlk=1e11` (the circuit README's leak test). Each pulse remains a read that writes when silent: this is the
  cell's own maintenance.
  - **Prediction (NOTES.md, section 6):** after the k branch's first maintenance write, the two branches carry the same
    memory to within noise. Over the last 100 pulses, the median of `vmem1(k) − vmem1(k+1)` is below half a dose,
    whereas it would stay near one dose if the bit survived.

## Kill criteria (fixed now; the direction stops if any holds)

1. **Noise does not decide.** In T1, no Δ point has a fraction of k outcomes between 0.1 and 0.9.
2. **Too narrow to place.** T1's fitted σ is below 0.005 write (about 6.7 µV).
3. **Not enough entropy where placed.** In T2, the upper end of the 95 % interval of the min-entropy is below 0.5 bit.
4. **The frozen result drifts.** In T3a, a k+1 run falls silent after its first pair of fires, or its `vmem1` moves
   by more than a quarter of a dose (0.34 mV) over the 40 pulses.
5. **(B) only.** In T3b, the median of `vmem1(k) − vmem1(k+1)` over the last 100 pulses is below half a dose: the
   "kept by refresh" form of (B) stops. (A) can go on.

A run that the simulator aborts is reported as such and run once more with the same `FAKEPID`; if it fails again it
is excluded and reported. Nothing else is excluded.

## What a pass would and would not show

A pass shows, in simulation under the repository's injected noise, that the write count of one cell can be decided by
noise with a placement accuracy that has been measured, and that the result survives further reads in one branch.
It would not show: the physical σ (the injected noise is about 4 times the device model in rms), any behaviour over
temperature or supply, a placement loop, the correlation between re-trainings, or anything about attacks.

## Budget

About 53 s for a noiseless 8-pulse run on one core; noisy runs are expected to be slower. S0 about 12 runs; T1 180;
T2 50; T3a up to 6; T3b 2 long runs. Four runs at a time. Expected total: about two to three hours.

## Note added after the runs (4 December 2026, about 20:40 UTC): seeds

- **Mismatch seeds used:** 56047 only (S0, T1, T2, T3 and the timing run). No other mismatch seed is planned.
  **Noise seeds:** `FAKEPID` = 560470001 to 560470180 (T1, and one replay of 560470003) and 560471001 to 560471050
  (T2, reused by T3).
- **Where 56047 came from.** The brief that opened this session said: "Reserved for you: seeds 56047, 84439 and
  91132." The kernel-R audit session then reported that these three are campaign v7's reserved seeds and asked for
  the runs to be redone on another seed. The v7 coordinator answered, at the owner's request, that 56047 is not
  reserved for v7: it is a five/seven-layer design seed that v7 already excludes from its draw and that had been
  simulated before, so these runs have no impact on v7 and need not be redone. They were kept, and listed here for
  v7's exclusion list. 84439 and 91132 were not used.
