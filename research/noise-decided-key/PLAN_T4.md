# T4: is the in-air state memoryless? Plan, predictions and kill criteria

Development, not preregistered. Written on 4 December 2026 and committed **before any T4 run**, with the owner's
agreement (he asked for the predictions to be committed). Context: [RESULTS.md](RESULTS.md), last sections (the
"coin in the air" and the race). Before T4, one earlier noisy run was replayed identically and two noiseless checks were made (below).

## Question

**T4 asks whether having survived the first read changes the probability of landing afterwards.**

After a cell's first fire at zero reserve ("in the air"), each further learning read either fires (state unchanged)
or is silent and lands it (one write, irreversible). If landing is memoryless, the hazard per read is the same at
every read. T4 compares the hazard at the first read with the mean hazard of the following ones, at 440 and 1320 µs.
An interval wholly above 1 would refute a constant hazard in that arm; an interval that contains 1 leaves the
question open. T4 does not measure directly what an owner could infer from an analog signal. Slow noise would break that:
the T1/T2 residuals of `vq_min` correlate at about 0.5 between consecutive reads, and still 0.48 three reads apart.

## Set-up

- Same cell as T1–T3: section `tt_mm`, mismatch seed 56047, 27 °C, injected noise (`noise.json`), `vinit` =
  0.3896461 V (T2's sweet spot), N = 24 pulses per run.
- Two arms, by pulse period:
  - **S1**, 440 µs (as T1–T3): 180 runs, `FAKEPID` 560475001–560475180;
  - **S3**, 1320 µs, three times the spacing: 90 runs, `FAKEPID` 560475201–560475290.
- The period changes through [`run_tper.py`](run_tper.py), a copy of `../circuit/run.py` whose only changes are the
  period (from `ND_TPER`) and the matching `tper` in the deck. Driver: [`nd.py`](nd.py) with `tper=`.
- Jobs: `T4_lead.jobs` (S1 1–112, this session), `T4_w3.jobs` (S1 113–180 and S3 1–15), `T4_w4.jobs` (S3 16–52),
  `T4_w5.jobs` (S3 53–90), run by three worker sessions on their own machines. Workers send back, per run, its name
  and its word (s/F per pulse); full CSVs stay with them.

Checks before this commit:
- `run_tper.py` at 440 µs reproduces T1's run at Δ = −40 µV (`FAKEPID` 560470003) byte for byte
  (`runs/chk_tper440.csv`);
- noiseless at the T4 `vinit`: `ssssFFFFF` at both 440 µs and 1320 µs (fire latency 0.996 and 0.9965–0.997).

## Analysis (fixed now): [`t4sum.py`](t4sum.py)

- A run enters the in-air state if its first fire follows exactly 4 silent reads. Reads after that fire are
  numbered j = 1, 2, …; the run lands at its first silent read; a run that never lands is censored at the end.
- Hazard h(j) = landed at j / at risk at j. Primary statistic per arm: **r = h(1) / h(≥2)**, with h(≥2) pooled over
  j ≥ 2, and a 95 % bootstrap interval over entering runs (10,000 resamples, seed 560475).
- A self-test on synthetic memoryless data (h = 0.22, 2000 runs) gives r = 1.06.

## Predictions

1. Pooled landing hazard per read after entry between 0.10 and 0.35 in both arms (T2 gave 0.22).
2. **Memory is present at 440 µs:** in S1, r > 1 (the hazard falls after the first read), with a 95 % interval
   above 1. Reason: about half of the injected noise variance is quasi-static over a run, so a cell that survives
   its first read is likely in a favourable slow excursion.
3. **Tripling the spacing does not remove it:** in S3, r > 1 as well. The injected flicker has no correlation time
   within a few ms (it starts at 100 Hz).

## Kill criteria (fixed now)

- **Memorylessness, as used by the race, is refuted** at a spacing if that arm's 95 % interval of r lies wholly
  above 1. If it is refuted in both arms, the race cannot rely on "waiting teaches nothing". The start time must
  then be fixed in hardware, interruptions before landing counted as events, and the fairness argument must assume
  similar noise spectra in A and B.
- **Inconclusive** if an arm has fewer than 40 entering runs: no verdict for that arm.
- A run the simulator aborts is run once more with the same `FAKEPID`; if it fails again it is excluded and reported.

## Budget

About 5.5 min per S1 run and about 16 min per S3 run, on one core (estimated from T1); about 2.5 h over four
machines with four cores each.

## Clarifications added after the T4 runs started (4 December 2026, about 22:15 UTC)

Wording only, at the owner's review; the analysis, the predictions and the kill criteria above are unchanged:
- the question is stated as "does surviving the first read change the probability of landing afterwards"; an
  interval containing 1 leaves memorylessness open, it does not establish it;
- the checks before T4 were one replay of an earlier noisy run and two noiseless runs;
- `t4sum.py` now prints the number of entering runs next to each ratio and the verdict "inconclusive" below 40
  entries, as the plan already required.
