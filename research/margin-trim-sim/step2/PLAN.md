# Margin trim in simulation, step 2: plan

Descriptive study, development only, **not preregistered**. Written before any step-2 run. It replays v6 rounds
with an **ideal trim**, on instances selected **post hoc** from v6's own results. It cannot bear a claim (section 6).

Step 1 (the pilot, `research/margin-trim-sim/XOR3_42193/`, pushed at 7796ceb9) ran the procedure below on one instance.
Its reproduction held byte for byte, and the trim gave room at K3. N0–N3 agreed with the trimmed seal.

## 1. Instances

Selected: the v6 instances that are eligible (the frozen v5 eligibility, `designated_noisy`), have no room at K3, and
have at least one completed noisy round that differs from the sealed word. A difference is any word letter, cell bit,
output or skew slot, as found by compare_d2's `differences`, whatever `applies` says. `step2/recount.py` recounted
this from the 15 published results branches and the 15 record branches, giving `step2/RECOUNT.json`:

- 76 eligible instances without room at K3. Of these, **19 are selected**:
  - XOR3: 12488, 32449, 39913, 41747, 45523, 80993, 99308;
  - ANDOR3: 24064, 30894, 42002, 43479, 50458, 66884, 67258, 71509, 73070, 89486, 99597;
  - NOT1: 76342.
- Their v6 noisy rounds:
  - **55 completed**: **26 differ**, **29 agree**.
  - 2 interrupted: ANDOR3_30894 N1 and ANDOR3_73070 N1.
- The 26 differing rounds:
  - XOR3: 12488 N3; 32449 N1, N2; 39913 N1, N2; 41747 N3; 45523 N1, N2; 80993 N1; 99308 N1.
  - ANDOR3: 24064 N1, N2, N3; 30894 N2; 42002 N1; 43479 N2; 50458 N2; 66884 N3; 67258 N2, N3; 71509 N3; 73070 N2;
    89486 N1, N3; 99597 N1.
  - NOT1: 76342 N2.
  - ANDOR3_99597 N1 differs in a cell bit and the output, not in a word.
- N0: 18 of the 19 agreed in v6. XOR3_12488's N0 was interrupted in v6, so it has no v6 baseline.

The recount equals the coordinator's list and counts.

## 2. The trim (as in the pilot)

- **Groups.** Every used group of every cell is trimmed, valid cells included. t = 0 when a group is already at its
  target.
- **Inputs.** Each cell's sealed K3 lean_cell, from the published seal. Every budget rule and the K3 allowance are
  unchanged.
- **Target.** ⌈step/2⌉ when testError ≤ trainError, else trainError + 1. step = dose for copy and either, 2·dose for
  both.
- **Trim.** t = (θ − s0 − target) mod step.
- **Ports.** copy: port 1. either: each port by its own group. both: the equal split (⌊t/2⌋, ⌈t/2⌉) when it keeps both
  caps, else bothGreedy. TRIMS.json records which was used.
- **Voltage.** Port p gets Δu0_p = −(τ_p/d)·D_p, with d the anchor dose and D_p the measured dose voltage (published
  record).
- **Offset.** Δvinit_p = Δu0_p/G_p. G_p is measured by a preset-only probe on the instance. A port more than 1 % off
  its wanted Δu0 is corrected once, and the correction is reported.
- **Deck.** The only change is the DC value of each port's `vinit` source, through `trimsim.py`'s wrapper of
  instrument.deck_text. No frozen file is edited.

## 3. Per instance

1. **Untrimmed reproduction:** stage_d6 run, stage_d7 augment, stage_d6 seal, with the published inverter gate and
   the published env_sha256 (the two substitutions).
   - Passes if the seal is byte for byte equal to the published MANIFEST sha256 and record_core_sha256 is equal.
   - On a failure, the worker stops everything (all its processes) and reports.
2. **Trimmed chain:** trims, probe, trimmed deck, inverter gate on the trimmed deck (XOR3, NOT1), trimmed stage_d6
   run (with the kernel check), augment, seal.
3. **Push before runs:** the trimmed seals are committed and **pushed** on the worker's branch before any network run
   of that worker. The runs take seal_log = that commit.
4. **Runs:** N0, N1, N2, N3 on the trimmed deck, all of them whatever the trim gave. N1–N3 use the v6 noise seeds,
   10·seed + round. Each run is extracted, the extract verified, and the raw trace deleted.
5. **Comparison** against the trimmed seal, N0 included:
   - XOR3 dates first, as v6: an arrival out of its sealed range makes the round "premise violated".
   - Then a stop by the run's own check.
   - Then compare_d2: its official verdict, and the differences from the trimmed sealed word.

## 4. Outcomes and denominators (fixed now)

- **(a) Instances.** Of 19: how many are eligible after the trim (kernel K0; XOR3 also the 1580 ns F margin and bound
  (a)), and how many have room_K3.
  - Each "not eligible" or "no room" after the trim is a **failure of the trim**. It is reported with its failing
    clauses, never dropped or replaced.
  - A failed reproduction is reported the same way.
- **(b) The 26 v6-differing rounds.** How many **agree** with the trimmed seal.
  - "Agree" means finished, no arrival out of range (XOR3), and no difference from the trimmed sealed word.
  - Every other outcome counts as not agreeing, with its category: differs, stopped by its own check, premise
    violated, not completed, or no sealed word (not eligible after the trim).
- **(c) The 29 v6-agreeing rounds (harm).** How many **no longer agree**, with the same categories.
- **(d) N0.** Agreement with the trimmed seal: 19 rounds, 18 with a v6 baseline.
- **The 2 v6-interrupted rounds.** They are run and reported, outside (b) and (c).
- **Reporting.** Every instance and every round is reported, with its v6 and trimmed outcome, its noise seed, and the
  official compare_d2 verdict.

## 5. Controls

- **(i) Zero-trim decks, no simulation.** For each published round of each instance, the wrapper's zero-trim deck
  sha256 must equal the published record's `input_spice_sha256`. `prepare` checks it and writes PREPARE_Wnn.json.
  - The noisy decks of N1–N3 are the same text (the noise seed reaches the simulator through the environment, not the
    deck). The seed is checked by each record's `noise_seed`.
  - Tried before this plan, without simulating, on the pilot and on ANDOR3_99597 and NOT1_76342: all equal.
- **(ii) Zero-trim replays, on worker W10.** XOR3_32449 N1, ANDOR3_99597 N1 and NOT1_76342 N2, through the wrapper,
  with the v6 run's own seal_log.
  - The record must equal the published one except `cost`. The trace digest is compared and reported.

## 6. Wording and limits

- **What it is.** An "ideal trim": each port's preset is set from the cell's own measures, exactly, in the simulator.
  The study is a "replay of v6 rounds": the same instances, mismatch samples and noise seeds. The selection is post
  hoc: these instances were chosen because v6 rounds differed.
- **What it cannot show:**
  - behaviour under other noise draws;
  - a real trim circuit (its resolution, drift and cost);
  - fresh instances;
  - any rate: the 19 are a selection.
  - An agreement here is a replay of one draw, not a prediction tested.
- **What could.** A later preregistered test, on fresh instances, with both arms (untrimmed and trimmed) on the same
  seeds.

## 7. Machines and procedure

Ten workers, each a v6-like machine (4 cores, the template's kit and noise worktrees, the pdk link, envcheck_layered4
ok). Two instances per worker, one XOR3 with one ANDOR3 where possible (cost order: XOR3 > ANDOR3 > NOT1). The
assignment is `step2/ASSIGN.json`:

| worker | instances |
|---|---|
| W01 | XOR3_12488, ANDOR3_24064 |
| W02 | XOR3_32449, ANDOR3_30894 |
| W03 | XOR3_39913, ANDOR3_42002 |
| W04 | XOR3_41747, ANDOR3_50458 |
| W05 | XOR3_45523, ANDOR3_66884 |
| W06 | XOR3_80993, ANDOR3_67258 |
| W07 | XOR3_99308, ANDOR3_71509 |
| W08 | ANDOR3_43479, ANDOR3_73070 |
| W09 | ANDOR3_89486, ANDOR3_99597 |
| W10 | NOT1_76342, and controls (ii) |

**Branch and files.**
- Each worker pushes only `evidence/margin-trim-sim-Wnn`, made from this plan's pushed commit: plain fast-forward,
  never force.
- Results go under `research/margin-trim-sim/step2/<instance>/` (W10's controls under `step2/controls/`).
- Scratch goes to `step2/.work/` (ignored).
- No extract part, raw trace or symlink is committed. Files with a local path (the trimmed inverter_gate.json,
  ENV.json) are replaced by a redacted copy plus the original's sha256.

**Commands.** From `research/layered-networks`, with PATH=/opt/layered-venv/bin first. Each long step is started
detached and watched in the foreground in waits of at most 9 minutes.

```
git fetch origin research/margin-trim-sim
git checkout -b evidence/margin-trim-sim-Wnn origin/research/margin-trim-sim
python -B ../margin-trim-sim/trimsim.py step2 prepare Wnn
python -B ../margin-trim-sim/trimsim.py step2 stage_d Wnn
git add ../margin-trim-sim/step2/PREPARE_Wnn.json ../margin-trim-sim/step2/<instance> ...
python -B ../margin-trim-sim/trimsim.py step2 gate
git commit; git push -u origin evidence/margin-trim-sim-Wnn
python -B ../margin-trim-sim/trimsim.py step2 runs Wnn <C1>
python -B ../margin-trim-sim/trimsim.py step2 control W10
python -B ../margin-trim-sim/trimsim.py step2 summary Wnn
git add ...; python -B ../margin-trim-sim/trimsim.py step2 gate
git commit; git push
```

- `prepare` checks the environment and that the procedure files equal this plan's pushed ones. It builds the kernel
  library, fetches the published files by branch name, and runs control (i).
- `stage_d` runs the untrimmed and trimmed chains of both instances in parallel within 4 cores.
- The first `git commit` is C1: the trimmed seals, before any network run. `runs` refuses if C1 is not on the
  worker's pushed branch or if a seal differs from the pushed one.
- `control` runs on W10 only. The last `git commit` is C2: runs, comparisons and OUTCOME.json.
- Commit points: C1 and C2 only. Author = committer = origin/main's last author. The subject is one line, with no
  trailer. The staged-content gate runs before each commit. Each push follows the workers' approval rule.

**Expected cost per worker**, from the pilot and the v6 walls:
- stage D: about 1–1.2 h;
- 8 network runs on 4 cores: about 1.5–2 h;
- W10: about 2 h with its controls.

Disk: at most 4 raw traces at once, about 11 GB or less.

After all workers: `research/margin-trim-sim/REPORT.md` gives (a)–(d), every instance and round, and the controls.
It is descriptive: what was measured and what was not.
