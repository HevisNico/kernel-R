# Margin trim in simulation, step 2: report

The 19 instances are those on which v6 found no room at K3 and a noisy round that differed from the sealed word.
After an ideal trim of each cell's initial gain, all 19 have room at K3, and every replayed round agrees with the
trimmed seal. That includes the 26 rounds that differed in v6, among them the five with a wrong network output. No
round that agreed in v6 stopped agreeing. The trim changes the prediction: 43 of the 91 training words are one write
shorter (18 of the 19 instances); the predicted outputs are unchanged. Every number below is recomputed by `step2/aggregate.py` from the ten
worker branches and is in `step2/SUMMARY.json`.

## Results

| outcome (PLAN.md §4) | result |
|---|---|
| untrimmed stage D reproduces the published seal byte for byte | **19 / 19** |
| eligible with room at K3 after the trim (none had room before) | **19 / 19** |
| (b) v6-differing noisy rounds that agree with the trimmed seal | **26 / 26** |
| of which the five v6 rounds with a wrong output | **5 / 5** |
| (c) v6-agreeing noisy rounds that no longer agree (harm) | **0 / 29** |
| (d) N0 agreeing with the trimmed seal | **19 / 19** |
| the 2 noisy rounds interrupted in v6 (ANDOR3_30894 N1, ANDOR3_73070 N1) | **2 / 2** agree |
| control (ii): zero-trim replays equal to the published record, except cost | **3 / 3** |

- **"Agrees"** means agrees with the trimmed prediction (the trimmed seal), not a return to the v6 word. No word
  changed other than the 43 that are one write shorter.
- **Wrong-output rounds:** ANDOR3_73070 N2, ANDOR3_99597 N1 (a cell bit and the output, no word), XOR3_32449 N1,
  XOR3_41747 N3 and XOR3_45523 N2.
- **All 76 trimmed rounds:** finished, none out of its sealed range, none stopped by its own check. compare_d2's
  official verdict is "agrees" for each one, the noisy prediction applying. The noise seeds equal v6's.
- **Control (i):** every zero-trim deck sha256 equals the published input_spice_sha256.
- **Control (ii):** each replay's trace digest differs from the published one only in its `date_line`.

Per instance. The v6 column gives N1 N2 N3: a = agrees, d = differs, i = interrupted.

| instance | worker | v6 machine | v6 N1 N2 N3 | v6 N0 | room K3 after trim | trimmed N0–N3 agree |
|---|---|---|---|---|---|---|
| XOR3_12488 | W01 | K13 | a a d | interrupted | yes | 4/4 |
| XOR3_32449 | W02 | K03 | d d a | agrees | yes | 4/4 |
| XOR3_39913 | W03 | K14 | d d a | agrees | yes | 4/4 |
| XOR3_41747 | W04 | K05 | a a d | agrees | yes | 4/4 |
| XOR3_45523 | W05 | K15 | d d a | agrees | yes | 4/4 |
| XOR3_80993 | W06 | K01 | d a a | agrees | yes | 4/4 |
| XOR3_99308 | W07 | K06 | d a a | agrees | yes | 4/4 |
| ANDOR3_24064 | W01 | K01 | d d d | agrees | yes | 4/4 |
| ANDOR3_30894 | W02 | K07 | i d a | agrees | yes | 4/4 |
| ANDOR3_42002 | W03 | K09 | d a a | agrees | yes | 4/4 |
| ANDOR3_43479 | W08 | K04 | a d a | agrees | yes | 4/4 |
| ANDOR3_50458 | W04 | K08 | a d a | agrees | yes | 4/4 |
| ANDOR3_66884 | W05 | K13 | a a d | agrees | yes | 4/4 |
| ANDOR3_67258 | W06 | K01 | a d d | agrees | yes | 4/4 |
| ANDOR3_71509 | W07 | K09 | a a d | agrees | yes | 4/4 |
| ANDOR3_73070 | W08 | K07 | i d a | agrees | yes | 4/4 |
| ANDOR3_89486 | W09 | K08 | d a d | agrees | yes | 4/4 |
| ANDOR3_99597 | W09 | K05 | d a a | agrees | yes | 4/4 |
| NOT1_76342 | W10 | K04 | a d a | agrees | yes | 4/4 |

## Method

- **What was replayed.** The selection (`step2/recount.py`, `step2/RECOUNT.json`): the v6 instances that are eligible,
  have no room at K3, and have a completed noisy round differing from the sealed word, per compare_d2. That is 19
  instances (XOR3 7, ANDOR3 11, NOT1 1). Their v6 noisy rounds: 55 completed (26 differ, 29 agree), 2 interrupted.
- **The ideal trim** (research/margin-trim, as in the pilot).
  - Every used group of every cell is moved to the target phase: ⌈step/2⌉, or trainError + 1 when testError >
    trainError. The trim t = (θ − s0 − target) mod step, computed from the cell's own sealed K3 values.
  - both cells take the equal split, which held everywhere.
  - Each port's preset `vinit` is offset by Δu0/G_p, with Δu0 = −(τ_p/d)·D_p. G_p (0.99966 to 1.00090) is measured on
    the instance. Every port landed within 0.19 % of its wanted Δu0.
  - Only the `vinit` DC values change, through `trimsim.py`'s deck wrapper. Every budget rule and the K3 allowance are
    unchanged.
- **Per instance.**
  1. Untrimmed stage D reproduction (byte for byte, with the published inverter gate and env_sha256 substituted).
  2. Trimmed stage D with the kernel check, then augment and seal.
  3. The trimmed seals committed and pushed before any network run.
  4. N0–N3 with the v6 noise seeds (10·seed + round), compared against the trimmed seal: XOR3 dates first, then the
     run's own check, then compare_d2.
- **The plan.** `step2/PLAN.md` was pushed before any step-2 run. `step2/AMENDMENT_1.md`, also before any network run,
  added a redaction step for three side files that held local paths; it changes no measurement or seal.
- **Pilot extract parts.** The 8 raw extract parts of the pilot (XOR3_42193 N0–N3) that were committed by mistake
  are kept off this tip. Their SHA256SUMS and PARTS.txt remain, and the branch history keeps the parts.
- **Machines.** Each worker branch descends from the plan commit 547eb5b0 by exactly two commits (C1 trimmed seals,
  C2 runs), with the procedure files unchanged. Each C1 seal equals the one in C2.

| worker | branch | C2 |
|---|---|---|
| W01 | evidence/margin-trim-sim-W01 | 36294482d4028a41b02bb64817c92e7de9619d92 |
| W02 | evidence/margin-trim-sim-W02 | 80da86fe6dcf08054b4b2651da0dfc31e44685c1 |
| W03 | evidence/margin-trim-sim-W03 | 028529a5ca17928b3aeed2889abdca97c870e56d |
| W04 | evidence/margin-trim-sim-W04 | bfe9e96b22620668ff9c918c5eef6dfbc580b506 |
| W05 | evidence/margin-trim-sim-W05 | e2c99d00e084dfc205ec6a3a51c0d5da83375244 |
| W06 | evidence/margin-trim-sim-W06 | 39f1e80997d76a6c297951f812aac9d45b10149f |
| W07 | evidence/margin-trim-sim-W07 | 81851f25d7f9e6c3d42aece8e5e3c1fc0ffff101 |
| W08 | evidence/margin-trim-sim-W08 | dece3ed04af8c8dba16ad6dd432bb2e42d3e172d |
| W09 | evidence/margin-trim-sim-W09 | b81db6624495e619d46ae7e5520968b42e7e3cb6 |
| W10 | evidence/margin-trim-sim-W10 | e4927f1592c9cc5149aabc4f05cd678e21837328 |

**Wall times per run**, 1 core:
- stage D: XOR3 3041–3670 s, ANDOR3 2348–3286 s, NOT1 190–200 s;
- N1–N3: XOR3 2671–3649 s, ANDOR3 1901–2888 s, NOT1 94–107 s.

## Scope

- **Ideal trim.** Each port's preset is set exactly from the cell's own measures, in the simulator. It is not a trim
  circuit.
- **Replay.** The rounds are replays of v6 rounds, on instances selected post hoc, with the same noise draws.
- **Budgets.** They were re-measured after the trim.
- **XOR3 timing.** The minimum F margin on c1_0 and c1_1 went from 1804–4672 ns to 3374–3408 ns, about 3.4 µs on
  every XOR3 instance.

The next test is a preregistered one, on fresh instances, with both arms (untrimmed and trimmed) on the same seeds.
