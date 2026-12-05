# T4: surviving the first read lowers the probability of landing afterwards

Development, not preregistered. Plan, predictions, kill criteria and analysis script committed before any T4 run:
[PLAN_T4.md](PLAN_T4.md) (commit da85c46a; wording clarified afterwards in a dated section, criteria unchanged).
Results of 4–5 December 2026, analysed with [t4sum.py](t4sum.py) as committed.

## Summary

- **The question:** does having survived the first read change the probability of landing afterwards?
- **Yes, in both arms.** The hazard at the first read after entering the in-air state is about three times the mean
  hazard of the following reads. By the committed criterion, **a constant hazard is refuted** at 440 µs and at
  1320 µs.
- The three predictions hold: pooled hazard between 0.10 and 0.35 (0.107 and 0.111, close to the lower edge); memory
  present at 440 µs; not removed by tripling the spacing.
- **Scope.** This refutes a constant landing hazard, a statement about *when* a cell lands. It does not measure who
  would win a race, nor whether a signal available to the owner would let them say in advance "if I start now, A is
  favoured". That bound remains to be measured.

## Results

| Arm | Period | Runs | Entering | h(1) | h(≥2) | r = h(1)/h(≥2), 95 % bootstrap | Pooled | Censored |
|---|---|---|---|---|---|---|---|---|
| S1 | 440 µs | 180 | 104 | 0.269 | 0.081 | **3.32** (2.07–5.12) | 0.107 | 22 |
| S3 | 1320 µs | 90 | 45 | 0.244 | 0.090 | **2.72** (1.18–5.29) | 0.111 | 9 |

Hazard by read j after entry (landed / at risk):
- S1: j = 1: 28/104 (0.27); 2: 14/76 (0.18); 3: 4/62 (0.06); 4: 5/58 (0.09); 5: 8/53 (0.15); 6: 6/45 (0.13);
  7: 5/39 (0.13).
- S3: j = 1: 11/45 (0.24); 2: 6/34 (0.18); 3: 6/28 (0.21); 4: 2/22 (0.09); 5: 3/20 (0.15); 6: 2/17 (0.12);
  7: 0/15.

Both arms have more than 40 entering runs, so both verdicts count. The fall after the first read is consistent with
the quasi-static half of the injected noise (RESULTS.md): a cell that survives its first read is likely in a
favourable slow excursion. Tripling the spacing does not remove it, as expected for flicker noise without a
correlation time at this scale.

## How the runs were made

- Same cell as T1–T3 (tt_mm, seed 56047, 27 °C, injected noise), `vinit` = 0.3896461 V, 24 pulses per run.
- S1: `FAKEPID` 560475001–180; S3: 560475201–290. Words (s/F per pulse) of the runner machines:
  [t4_words_w3.txt](t4_words_w3.txt), [t4_words_w4.txt](t4_words_w4.txt), [t4_words_w5.txt](t4_words_w5.txt),
  [t4_words_w5b.txt](t4_words_w5b.txt) (combined in [t4_words_workers.txt](t4_words_workers.txt)); the lead's runs are
  the CSVs `runs/t4s1_r001`–`r100`. Analysis output: [T4.json](T4.json).
- Incidents, none affecting the analysis:
  - a container restart stopped the lead's batch after 24 runs; it resumed (finished runs are skipped);
  - to finish sooner, the lead's runs 89–112 were split off ([T4_lead_part2.jobs](T4_lead_part2.jobs),
    [T4_lead_w4.jobs](T4_lead_w4.jobs), [T4_lead_w5.jobs](T4_lead_w5.jobs), commit 376883a6). The lead stopped its
    batch for this: runs 73–76 were killed mid-run, which left `runs/t4s1_r073`–`r076.failed`; all four were run again
    in full (their CSVs are the ones used). W4 declined the extra job without the owner's confirmation and the lead
    ran 89–100 itself; W5 ran 101–112;
  - replay check of the runner machines' first runs: see below.

## Replay check (shim)

`nd.py` compiles the getpid shim without a temporary file. On each runner machine the first four runs started together
and may have read a half-written shim, which would seed their noise by the real process id (as happened to two
race-order runs). The statistics do not depend on it: such a run is still a valid noise draw. But it would not
replay. Worker 2 replays those 12 runs (W3 r113–116, W4 r016–019, W5 r053–056) with a shim compiled once beforehand.

Result: the 12 replayed words ([t4_words_replay.txt](t4_words_replay.txt)) are identical, pulse for pulse, to the
runner machines' words. Those first runs were seeded by their `FAKEPID` as intended. (Words, not full CSVs, were
compared. A single run's word can repeat by chance under another noise draw, the commonest word occurring in about
half the runs, but all 12 matching by chance is unlikely: the product of their frequencies is well below 1 %.) The shim
defect of `nd.py` is fixed afterwards in its own commit; the fixed version was not used for T4.
