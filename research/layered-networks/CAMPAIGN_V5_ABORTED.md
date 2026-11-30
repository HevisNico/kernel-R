# Combined campaign v5: abandoned before its freeze (2026-11-29)

This note records that the v5 design of the combined campaign (NOT1, ANDOR3, XOR3) is abandoned. Nothing was frozen and
nothing was preregistered: the freeze branch `research/layered-campaign-freeze` is still at `5d02acce`, the v5
preregistration exists only as a draft, and no seed of a v5 rehearsal 2 or campaign was drawn. No claim is made or
withdrawn by this note.

## Why

The scientific rules of v5 were decided. Its machinery was not readable any more. Each risk met during development had been answered
with one more mechanism:
- a seal pushed per instance before its network stages;
- rules for defective seals;
- duplicates across machines;
- a public-beacon seed draw with a scan of every branch;
- a conditional rehearsal wave.

The draft preregistration had grown to about 7 300 words. On 2026-11-29 the end-to-end tests of the candidate launcher
(`c501fdf4`) were run for the first time. Most failures came from the test fixtures and the comparison tool, not from
the code under test: E11, E12, E13 and E15. E6 is read as unable to run as designed in one container (not confirmed on
its output). The end-to-end run was not completed: E14 (the analysis on a launcher root) had not finished, and E5, E7
and E8 were stopped, when this note was written. Code reading and independent
reproduction found no defect in the pinned code that would change a verdict, a count or the blinding. But a design
whose own tests fail mostly on their machinery cannot be followed by a reader. It is set aside.

## What is kept

These are reused by the next design. They were obtained before this note and do not depend on the v5 launcher.
- The exploratory XOR study, in three steps, with a rule sealed before every replay. In step 3 there were 540 replays
  over 20 seeds. The variant rule called `F` right 310 times out of 310 and `s` right 475 times out of 482. At the
  separations met in the network (0.8, 1.6 and 2.0 µs) it made no error on any cell; its seven errors lie between 6.4
  and 8.8 µs.
  [Step 1](https://github.com/HevisNico/kernel-R/blob/b68fcccc/research/layered-networks/dev/rehearsal1/xor_step1/STEP1_REPORT.md),
  [step 2](https://github.com/HevisNico/kernel-R/blob/b68fcccc/research/layered-networks/dev/xor_step2/STEP2_REPORT.md),
  [step 3](https://github.com/HevisNico/kernel-R/blob/b68fcccc/research/layered-networks/dev/xor_step3/STEP3_REPORT.md).
- The XOR3 eligibility rule (the 1 580 ns margin) and the sealed arrival ranges derived from it.
- The group sizes from the yield lot: 60 NOT1, 32 ANDOR3, 53 XOR3.
- The two levels, noiseless (K0) and noisy (K3), counted separately.
- Stage D with the Lean gate.
- The byte regeneration of every prediction by the analysis.
- The controls U and S.
- The blocking chain check before a machine runs.
- The seeds already used, which stay excluded from every future draw.

## What comes next

A new design, campaign v6. Its launcher is the layered chain's driver at the freeze `5d02acce`, which ran rehearsal 1
on 12 machines. From the function-family campaign, which ran 204 runs to completion, it takes the prediction record
published once and the single analysis. It runs all stage D work first, publishes the prediction record once per
machine, and only then runs the network stages. Its preregistration is written first, and the code does only what it
states.

## Where everything is

Every branch is left as it is. Nothing is deleted or rewritten. Tips at the time of this note:

| branch | tip |
|---|---|
| `research/campaign-v5-dev` (the v5 candidate, draft preregistration, launcher, analysis) | `b68fcccc` |
| `research/campaign-v5-tests` | `4117af7d` |
| `research/layered-campaign-freeze` (unchanged since the withdrawn campaign) | `5d02acce` |
| `research/layered-campaign-dev` | `7fa3693e` |
| `research/layered-campaign-int` | `54689b62` |
| `research/xor-step1` | `e12463c4` |
| `research/xor-step3-replay-H1` … `H5` | `2fa13d25`, `d82ab936`, `42b344e9`, `343915c7`, `5207ad4e` |
| `evidence/combined-rehearsal-K01` … `K12`, `-analysis`, `-draw`, `-draw-result` | unchanged |
| `evidence/combined-seals-K01` … `K12` | unchanged |
| `archive/combined-campaign-stop/*` | unchanged |
