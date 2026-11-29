# Plan v5, step 4: the single launcher (design, development only)

**Decision: option A** (decided 15:19Z, after review). The new file `launch_v5.py` runs the steps that `campaign.py steps` prints. campaign.py stays unchanged and pinned.

Three rules hold throughout:
- launch_v5.py **never calls campaign.py's scheduler**: not `cmd_run`, not `cmd_launch`, not `cmd_resume`, not `Instance.chain`. If it ever has to, the work stops and is reported.
- It imports a small, named set of campaign.py functions as a library (§2). Every other behaviour is written in launch_v5.py and listed here.
- The measuring code is called unchanged, each step a subprocess with the argv that `campaign.py steps` gives:
  - stage_d6.py, or the v5 wrapper of §6;
  - indeck_noise4.py;
  - sealpush2.py;
  - controls4.py;
  - compare_d2.py.

## 1. campaign.py behaviours that launch_v5.py replaces, and where the noise rule lives

| campaign.py today (e12463c4) | launch_v5.py |
|---|---|
| Scheduling: every instance at once, limited only by the `cores` budget (cmd_run, campaign.py:1011-1013; Budget :512-531). | Its own scheduler. At most 2 XOR3 instances in flight; the other tags follow the same `cores` budget. |
| The N0 cut-off: `Instance.chain` returns None when `round(0)` fails, and then no N1–N3 starts (:691-692, :1025-1028). | **Noise rule.** N1–N3 are submitted for every DESIGNATED instance once its seal is public, whatever N0 gives, including when N0 fails. A round that cannot start or finish keeps a status entry with its cause. |
| room_K3 selects the noisy rounds (:693, :1025-1028). | **Noise rule.** The designated list is read from the sealed prediction.json (`designated_noisy`, §6). It equals the frozen eligibility at seal time (XOR3: K0, margin clause and bound (a); NOT1 and ANDOR3: K0). room_K3 is not read. |
| The K3 budget stops the K0 chain before D (`inv/K3_BUDGET.json` not ok, :685-690). | K3_BUDGET.json is recorded in status.json; the scheduler does not read it. But an allowance mismatch fails the inverters step (indeck_noise4.py exits 1), so the instance has no stage D and no seal; no other K3 condition stops the K0 chain. |
| U: per group, after the group's chains, on the first K0-eligible instance (:1029-1033). | Unchanged in rule. launch_v5.py submits it at the same point, with the argv that `steps` prints. |

The noise rule therefore lives in exactly two places: the sealed `designated_noisy` field (written by the stage-D wrapper, §6) and launch_v5.py's scheduler, which reads only that field. analysis.py's noise report (DESIGNATED / FINISHED / COMPARED) reads the same field.

**K3 as an official level (decision of 2026-11-29T21:10:38Z; counted set and XOR3 official under noise 2026-11-29T21:13:07Z; R1 and R2 2026-11-29T21:16:05Z): no launcher change.** A K3 candidate has room_K3 and the frozen v5 eligibility. In stage D, room_K3 implies K0 eligibility (stage_d.py:338, `room = elig and …`), so every K3 candidate is designated, and launch_v5.py already runs N1–N3 on it, whatever N0 gives. The designated set is a superset of the K3 candidates; the K3 counting is the analysis's (analysis_v5.layer_k3_v5, R1). room_K3 is read by the analysis from the seal, where stage D's own gates set it; launch_v5.py still never reads it, and K3_BUDGET.json is still recorded and not read by the scheduler; an allowance mismatch fails the inverters step (indeck_noise4.py exits 1), so the instance has no stage D and no seal; no other K3 condition stops the K0 chain.

## 2. What launch_v5.py imports from campaign.py, unchanged

- `check(mode, template, plan)`: the template, plan, pins and tree refusals (it calls load_template, check_plan, resolve_trees and pins_check).
- `set_env`, `build_kernel`, `check_trees`, `inventory`, `free_gb`, `ngspice_running`, `processes_on`, `run_child`, `on_signal`, `write_once`, `dumps`, `sha`, `now`, `after_comparison`, `remote_duplicate`, `untrained`.
- `Machine` and `Instance` as data holders. Their `step` method (one step: status entry, time limit, outputs sha256) is reused. Their `chain` and `round` methods are never called.
- If any of these turns out to drive scheduling itself, it is not used, and the gap is reported.

## 3. The six review points

### 3.1 Every refusal of campaign.py in campaign mode

Each one is either made by the same imported function, or re-made in launch_v5.py with the same message. None is dropped.

| Refusal (campaign.py line) | In launch_v5.py |
|---|---|
| mode neither campaign nor test (:281) | `check` (imported) |
| campaign mode without the frozen template sha256 (:285); test mode with the frozen template (:287) | `check` |
| template keys missing or extra (:293); not stage_d6 / controls4 / dry seal (:295); time_limits or duplicate_wait incomplete (:297); seal_push not {remote, dry: false} (:299) | `check` |
| kit/noise commit not a full hash (:370); no clean worktree at it (:373); K3 budget sha differs (:377) | `check` |
| plan differs from the template (:387) | `check` |
| FREEZE_PINS mismatch, file not pinned, or unclean tree (:390, pins_refusal :195-205) | `check`, plus launch_v5.py's own pin entry (§3.2) |
| tree not at the pinned commit (:432, check_trees) | `check_trees` (imported) |
| envcheck_layered4 fails (:460, :1090) | `set_env` (imported) at run start, and a blocking check before launch |
| mixed environment in OUTROOT (:467) | `set_env` |
| kernel Lean sources differ (:483); no lean binary (:488); kernel library does not build (:503) | `build_kernel` (imported) |
| an instance run under another ENV (:583) | `Instance` (imported) |
| a step output changed after it was recorded (:600) | `Instance` |
| OUTROOT started with another plan or template (:978, write_once) | `write_once` (imported) |
| ngspice already running (:988, :1094, :1115) | `ngspice_running` (imported), at launch, run and resume |
| processes still run on OUTROOT (:991, :1118) | `processes_on` (imported) |
| driver of OUTROOT still running (:996, :1112) | re-made: DRIVER_PID + `alive` |
| disk below disk_launch_gb at launch (:1087) | re-made with `free_gb` and the template's value |
| OUTROOT exists and is not empty at launch (:1096) | re-made, same message |
| resume on a root never launched (:1109) | re-made, same message |
| *(new)* the chain check XOR3_88529 case 3 fails, or envcheck fails, before the first run | launch_v5.py, §4 step 3 |
| *(new)* container changed (boot_id) | launch_v5.py, §4 step 7 |
| *(new)* a third XOR3 would start | launch_v5.py scheduler, which holds it (no refusal: it waits) |
| *(new)* a staged path outside the batch at commit time | launch_v5.py, §4 step 9 |

The disk guard during the run (disk_guard_gb; C<n> exempt, GUARD_EXEMPT.json) is the `Machine.guard` that `Instance.step` already calls. It is kept unchanged.

### 3.2 How analysis.py recognises a launch_v5 root

- Today campaign mode refuses any root whose ENV.json `campaign` differs from {driver_sha256 = sha(campaign.py), template_sha256 = FROZEN_TEMPLATE_SHA256, mode CAMPAIGN} (analysis.py:2141-2144, root_driver :1345-1349).
- **A trap to avoid.** campaign.py's `load_template` writes `driver_sha256 = sha(__file__)`, which is campaign.py's own file (campaign.py:301). Imported into launch_v5.py, it would record campaign.py's sha256. A launch_v5 root would then pass as a campaign.py root, silently.
- So launch_v5.py replaces that field before `set_env` writes ENV.json:
  - `driver_sha256` = sha(launch_v5.py);
  - `steps_provider_sha256` = sha(campaign.py);
  - `driver = "launch_v5"`.
- The new analysis accepts exactly one driver pair, (launch_v5.py, campaign.py), both pinned in FREEZE_PINS.json, with the frozen template and mode CAMPAIGN.
- What remains of the refusal: any other driver, any other template, test mode, and a mix of drivers across roots are all still refused. Roots of the old campaign.py driver are refused in v5 campaign mode. Rehearsal 1 is read only by the regression harness, in test mode.

### 3.3 Byte-identity of the OUTROOT, including the state files

- Proof: the same test template and plan, run once with `campaign.py run` (test mode) and once with launch_v5.py, on a NOT1 instance with no noisy round. Then `diff -r` of the two roots. NOT1 is used so that the noise rule and the XOR3 limit do not apply.
- Every difference is listed and explained. Expected differences, to be confirmed by the run:

| File | Same? | Why |
|---|---|---|
| status.json, D/, seal/, N0/, comparison.json, SHA256SUMS of an instance | identical apart from dates, wall_s and cpu_s | same steps, same argv |
| ENV.json | differs | the `campaign` block (§3.2) |
| TEMPLATE_CHECK.json | identical | written from `check`'s result |
| PLAN_INPUT.json, PLAN.json, PLAN_RESOLVED.json, trees.json | identical | same writers |
| INVENTORY_START, INVENTORY_END | differ in uptime_s and at | times |
| DRIVER_PID, DRIVER_PIDS.log | differ | other pid, and launch_v5.py's command line |
| SIGNALS.json | absent in both unless a signal is sent; the signal test checks it separately | same `on_signal` |
| DISK_AT_LAUNCH.json | differs in free_gb | machine state |
| RESULT_INSTANCES.json, RESULT.json, INSTANCES_DONE, DONE | identical structure | launch_v5.py builds them with the same summary code; RESULT.json gains `designated_noisy` and the round causes only in v5 roots |
| driver.log | differs | other driver |
| CHECKS.json, RUNS_TABLE.tsv, OPS_NOTE.txt, CONTAINER_CHANGED.json | only in launch_v5 roots | new files |

- **The criterion now applied** (dev/campaign_v5/identity_diff.py, its docstring), with no tolerance rules:
  - blocking, the scientific equalities S0–S10 only: byte identity of the decks, N*/input.spice, the inverter traces, the .olean files and the prediction's Lean file; record_core; D/prediction.json but its two run hashes; B's seal = V5 = D but /v5 and the three /code entries; inverter_gate.json and MEASURE.json but times, paths and log hashes; noisy_record.json but seal_log and cost; trace.digest.json but /date_line; the comparisons' verdict, differences and compared; the same steps (v5 apart) and statuses;
  - not blocking: every other difference is listed by pointer (or as a line diff), read once and signed. That includes RESULT.json and A's /controls/U: on a machine not assigned the U control, campaign.untrained writes, per instance, the placeholder {instance, ok: None, why: "U of this group runs on another machine"}.
- **Limits**, stated in ENV_TEST_RUN_SHEET.md §5: one NOT1 instance; no repeated run of the same launcher; listed fields accepted for their nature, not by a measure of their variability; XOR3 covered by E5 and E14; the U control and room_K3-false not exercised.

### 3.4 Resume after interruption

- **Kept unchanged:** "nothing is rerun, we resume".
  - A step found "running" at a run start becomes "interrupted" and stays so.
  - A step not done (failed, timeout, interrupted, refused) is never started again.
  - Its instance ends there, "not completed".
  - This is the rule `Instance.step` already enforces (campaign.py:605-608).
- **Skip markers** are only that rule's other half: a "done" step whose outputs still match their recorded sha256 is skipped, and a changed output refuses (:600). This replaces my earlier "redo partial outputs in a fresh folder", which is withdrawn.
- **Container recreation** (the container's identity changed). The identity is launch_v5.container_id: the kernel's per-boot UUID, /proc/sys/kernel/random/boot_id, or, if it cannot be read, /proc/stat's btime. `uptime -s` is NOT an identity: procps computes it as now − /proc/uptime truncated to the second, and two calls in one boot can differ by a second (seen in the environment test: 136 × 18:52:24 and 64 × 18:52:25 over 200 calls). It is recorded as information only:
  - the steps that were running become "interrupted" at the next run, by the same rule;
  - the checks of §4 step 3 rerun before anything starts.
- **No moves.** v5 moves no seed; a lost machine's unstarted seeds are "not executed" and stay in the report with their cause.

### 3.5 Cross-machine duplicates and the wait for the home seal

- **Kept unchanged.** launch_v5.py calls campaign.py's `remote_duplicate` (imported) after the machine's instances, one duplicate after another, as campaign.py does.
- It keeps the wait on the home's SEALS.txt line, every duplicate_wait.interval_s = 60 s for up to limit_s = 21 600 s (6 h, from the frozen template).
- It also keeps the fix of efa09019. The duplicate records and verifies the seal at its *introducing* commit on home_branch (first-parent), not at the branch tip. That is where the earlier duplicate defect lay: a fetch after the home branch had advanced.
- RESULT_INSTANCES.json and INSTANCES_DONE are written before any duplicate starts waiting, so a machine's own results never depend on another machine's seal (campaign.py:78-81).
- Independent test case 10, "duplicate fetching its seal after the origin branch advanced", covers this path.

### 3.6 The "timing + word" seal between D and N

- **Who writes it:** the stage-D step (the v5 wrapper of §6) puts these fields into D/prediction.json:
  - the eligibility clauses and the three margins per both cell;
  - bound (a);
  - the per-port sealed ranges;
  - the announced letter per two-port read;
  - `designated_noisy`.
  The `seal` step (stage_d6 seal → seal.py) then seals those bytes as they are.
- **Who pushes it:** the `sealpush` step (sealpush2.py push), one at a time per machine, as today. It writes seal_push.json with pushed, commit, branch and pushed_at.
- **What stops N0 from starting before the seal is public:**
  - The gate of `Instance.round` is kept, re-made in launch_v5.py: seal_push.json must say pushed true with a 40-hex commit, then a wait until seal_push_delay_s after the push, then N<n>/SEAL_LOG.json. The commit is passed to controls4.py as seal_log=.
  - New in v5: before N0, launch_v5.py also checks that the commit is public, by a read-only `git fetch` by name of the seal branch and an ancestry check of the commit. It logs the result. If the check fails, N0 does not start, and its status gives the cause.

## 4. What launch_v5.py does, in order

1. **Freeze.**
   - It takes the freeze id (a full 40-hex commit) and runs only from a clean detached worktree at that commit.
   - FREEZE_PINS.json is verified by `check` (pins_check).
   - launch_v5.py and the v5 modules (arrival_bound.py, eligibility_v5.py, stage_d7.py, report_v5.py, v5_rules.py) are added to FREEZE_PINS.json.
2. **Inventory.** INVENTORY_START via `inventory`, plus hostname. Then UTC time in the batch log.
3. **Blocking checks before the first run, and again after any container recreation:**
   - envcheck_layered4;
   - the chain check XOR3_88529 case 3, using dev/rehearsal1/replay/replay.py of the freeze on the published instance folder:
     - compared with CHAIN_CHECK_REFERENCE.json, with no search: replay.json's sha256 468b166c…, and the raw with its single "Date:" line deleted (that line and its newline only), sha256 f308736c… and 16 170 817 bytes;
     - the published full-raw sha256 f7ae92bc… and Date line are kept in the reference as a cross-reference only.
   - The results go to CHECKS.json. A failure means nothing starts.
   - `run` called directly makes the same gates (run_gates): the allowance check, and in campaign mode it refuses unless the last CHECKS.json entry is ok and carries this container's identity (container_id). `resume` also makes the allowance check. A batch refused for disk during the run (a smaller proven space at a resume) closes every pending job as "not run" with that cause, and the loop ends.
4. **The machine's plan** (PLAN_K<nn>.json, the campaign's per-machine plan; "run list" was step 3's word). Every date it implies is checked in integer ns before the start (no float; T on the 400 ns grid at offset 100; increasing). Its sha256 goes into the log.
5. **Detached launch.**
   - `setsid nohup` of its own `run` mode (as campaign.py:1071-1080), with DRIVER_PID and DRIVER_PIDS.log.
   - A ps proof before the first run: runner pid, sid and pgid, plus the calling shell's sid, which must differ.
   - A second proof by the runner at about 2 min: `ps -o pid,ppid,sid,pgid,etime,cmd --sid SID`.
6. **Scheduling** per §1.
7. **Container watch.** A recreated container kills the runner with it, so the runner cannot be the one to notice.
   - Detection is at `resume`: it compares the container's identity with the one the launch recorded in CONTAINER_START.json (a root without it counts as changed), writes CONTAINER_CHANGED_resume_<k>.json (old value, new value, time) and reruns step 3 before anything starts.
   - As a second safeguard, the runner reads the container's identity before every step, and stops without starting anything if it changed.
8. **Resume** per §3.4.
9. **Batch layout and commit.** One layout on every machine:
   - `<batch>/SHA256SUMS`;
   - `RUNS_TABLE.tsv` (instance, step, start and end in UTC, rc, cpu_s, wall_s);
   - `CHECKS.json`;
   - `OPS_NOTE.txt`, pre-filled: machine, the container's identity (and uptime -s, for information), both ps proofs, the checks, and "no symbol or latch was read from any record by the launcher";
   - the OUTROOT.
   - One commit. It is refused if any staged path lies outside `<batch>/`.
   - launch_v5.py never pushes the batch. Pushing it is a manual step. The seal pushes of §3.6 are sealpush2's, as today.
10. **Seed moves: none.** v5 moves no seed; a lost machine's unstarted seeds are "not executed" and stay in the report with their cause.
    - Decided 2026-11-29: a plan derived for a moved seed passes `check`, but the analysis accepts only the 12 plans of the split, byte for byte, so a moved seed's root would refuse the whole analysis. No whole-plan move either.
    - The rule `move_plan` is kept in development only (dev/campaign_v5/move_plan_dev.py, with the cases H01–H09). Only the case adapter imports it; no launcher or analysis code does, and it is not frozen.

## 5. The rehearsal-1 regression (step 1, item 9)

It runs on 7 roots, taken read-only by name from evidence/combined-rehearsal-K<nn>:
- out_K01/XOR3_88529
- out_K03/XOR3_27735
- out_K04/XOR3_29179
- out_K05/XOR3_46230
- out_K06/XOR3_75255 (N0–N3)
- out_K07/XOR3_70285
- out_K12/DUPX_XOR3_27735, the duplicate, which uses its original's inv/ and D/

## 6. The stage-D wrapper (to be written)

- A new `stage_d7.py`, in the stage_d6.py pattern: it calls stage_d6 and then restamps prediction.json canonically, with no change to stage_d.py.
- It adds:
  - `eligibility_v5`: the clauses, the three margins per both cell, bound (a), the reasons;
  - `arrival_ranges`;
  - `announced`: per two-port read, a letter or abstention, from the frozen variant at every sealed schedule;
  - `designated_noisy`: true exactly when the frozen eligibility holds.
- `eligible_K0` keeps the kernel's value. The v5 eligibility is a separate field, and analysis v5 counts on it.

## 7. The guard (decision of 15:20Z)

"The 50 ns guard is computed on N0 and applied as is to N1–N3." It is a single constant, arrival_bound.GUARD_NS = 50. The justification note goes into the freeze: GUARD_NOTE.md, next to this file.

## 8. Tests to write (independent test cases)

- **Refusals:** every row of §3.1, each with its message.
- **Driver recognition:** a launch_v5 root is never accepted as a campaign.py root, and the reverse; a mix of the two refuses.
- **Byte identity:** the §3.3 diff, with any unexpected difference failing the test.
- **XOR3 limit:** a third XOR3 never starts while two run.
- **Noise rule:**
  - N0 fails, and N1–N3 still start for a designated instance;
  - a non-designated instance gets no noisy round;
  - room_K3 false does not matter;
  - the scheduler does not read K3_BUDGET.json; an allowance mismatch fails the inverters step (indeck_noise4.py exits 1), so the instance has no stage D and no seal; no other K3 condition stops the K0 chain.
- **Resume:** an interrupted step is never rerun; a done step with a changed output refuses.
- **Container watch:** the container's identity (boot_id) changes between two steps, so the runner stops, and resume reruns the checks first. An alternating `uptime -s` changes nothing.
- **Commit:** a staged path outside the batch is refused.
- **Seal gate:** N0 does not start before seal_push.json says pushed, nor before the commit is fetched and found public.
- **Duplicates:** the duplicate fetches its seal after the home branch advanced (the efa09019 path).

## 9. The review of 367be6b7 (favourable), and what it adds

1. **Pushes, and who makes them.** Two kinds of push exist in a batch. Each one needs an approval written in advance, naming the branch and the folder; otherwise it is either unauthorised or blocks the lot until the approval is given.
   - Seals: sealpush2.py pushes one commit per instance to the machine's seal branch (evidence/<campaign>-seals-K<nn>, the template's `seal_push`), automatically, between D and N0.
   - The batch: one commit of `<batch>/`, pushed by a manual step, never by launch_v5.py.
   - The wording of that approval is pending. Without an advance approval covering the seal pushes, the seal push cannot run unattended.
2. **Seed moves.** v5 moves no seed; a lost machine's unstarted seeds are "not executed" and stay in the report with their cause (§4.10).
3. **The duplicate defect, chronology.** efa09019 (2026-11-27 18:26Z) is NOT an ancestor of 5d02acce (14:39Z), the tree that ran rehearsal 1; 5d02acce is an ancestor of efa09019. The NOT1_18985 defect ("DIFFERS at /seal_log/commit": K10's duplicate recorded the home branch's tip, which K09 had advanced with a later seal, instead of the commit that introduced 18985's line) therefore happened WITHOUT the fix, and efa09019 is the fix made for it.
   - The independent test case reproduces that situation exactly: home K09 pushes the seal of NOT1_18985, then another seal; duplicate on K10. It must pass with `seal_log/commit` equal to the introducing commit. The field is compared, never excluded from the comparison.
4. **stage_d7 is verifiable.** Test: the stage_d7 prediction.json with `v5` and its three `code` entries removed is byte-identical to stage_d6's, and record.json is unchanged (tests/test_report_v5.py, test_augment_strip_is_byte_identical). It is flag_step3.py's construction.
5. **Eligibility and announced letters agree.** v5 never announces a silence: for an eligible instance, `announced` is F at every sealed schedule, on every two-port F read (1 580 − 1 089.45 = 490 ns of room at 2.0 µs). stage_d7 asserts it and stops loudly otherwise. For an ineligible instance `announced` is absent: nothing is asserted.
6. **Container recreation**: see §4.7, detection at resume.
7. **What "nothing is rerun" costs.** A container recreated when an idle session wakes loses every instance in flight on that machine: they stay "not completed" and are never resumed. The rule is unbiased and is kept. RESULT publishes, per machine, the number of instances lost by interruption. Rehearsal 2 measures that rate. In rehearsal 1, one instance was lost this way: ANDOR3_66680 on K12 (D interrupted).
8. **The K3 budget, as a scheduler condition, no longer stops the K0 chain.** Still, an allowance mismatch fails the inverters step (indeck_noise4.py exits 1), so the instance has no stage D and no seal; no other K3 condition stops the K0 chain. On the archived yield lot this changes no rate: the yield lot ran campaign_run3.py up to D, without any K3_BUDGET step (no inv/K3_BUDGET.json on any of evidence/yield-lot-K01..K12), and all 56 instances reached D with status "done". So 0 instances were stopped before D for that reason, and the sizes 53 / 60 / 32 rest on rates the change does not touch.
9. **How stage_d7 runs.** `campaign.py steps` prints stage_d6's argv for D. launch_v5.py does not change that argv: it runs `stage_d7.py augment SPEC D_DIR inverters=…` as ONE EXTRA STEP, named "v5", between D and seal. status.json therefore has one more step entry than campaign.py's. That is a listed difference of the §3.3 diff.

## 10. The launch rule: N0 first (decision of 2026-11-29, with two precisions adopted after review)

- Sizes: 145 instances, NOT1 60 / ANDOR3 32 / XOR3 53. The indicative budget of 280 core-h replaces, for this campaign, the ceiling and its cut rule (YIELD_LOT_RULE_2.md §4). The expected cost is about 300 core-h including controls, an estimate. No size cut is ever applied, so launch_v5.py has no cut logic.
- "Going below 53 XOR3 would reduce the probability of obtaining 20 held instances; it would remain possible."
- "No N0 will be sacrificed to run a noisy round. A failure can still prevent an N0 from finishing."
- The instances designated for N1–N3 stay designated from the seal on.
- **Per machine.** Each launcher knows only its own plan. The noisy rounds on a machine start only once EVERY one of that machine's own D and N0 steps has finished or has a documented final status (done, failed, timeout, interrupted, refused, or held for disk with its cause). So a lost machine never blocks another machine's noisy phase, and a step that cannot finish does not block its own machine's noisy phase forever.
- **Duplicates.** The cross-machine duplicates wait up to 6 h for the home seal, and they do NOT block the noisy rounds. Each one runs as soon as its seal is available, and it has priority over noisy rounds for cores, so that no N0, own or duplicate, is sacrificed.
- Every noisy round not executed stays visible in the report with its cause, for example "machine's D/N0 phase never closed" or "seal not public".
- **How the running loop applies it.** Runner.schedule is the one scheduling loop. At every completion, and every 30 s, the pending jobs go through `v5_rules.start_decision`, then `v5_rules.disk_decision`. The independent cases call the same two entry points (`launch_v5.decide`, `launch_v5.disk_gate`).
  - The jobs are: per instance, the chain parts deck, inv (front only), D (D, v5, seal, sealpush) and N0 (N0 and C0), each pending only once the previous part is done; one job per duplicate; U, once its group's chains are final; and N1–N3 of every designated instance, once its chain is final.
  - A chain part that does not finish closes the later parts as "not run", with the cause. A designated instance whose N0 failed keeps N1–N3.
  - An XOR3 instance is in flight while one of its chain parts or noisy rounds runs, and also between two chain parts, so that a started chain keeps its place. A duplicate waiting for its home seal holds no core.
  - JOBS.json records every job's final status and cause.
- **Tests** (added to §8):
  - no N1 starts on a machine while one of its own D or N0 steps is running or not yet started;
  - a failed D, or an interrupted N0, counts as a final status and lets the noisy phase start;
  - a duplicate still waiting for its seal does not delay the noisy phase;
  - a duplicate whose seal arrives during the noisy phase takes the next free core before any queued noisy round;
  - a designated instance whose N0 failed still gets N1–N3.

## 11. Disk (requirement of 2026-11-29)

### 11.1 Measured sizes, rehearsal 1

Raw sizes come from each round's trace.digest.json `size` on evidence/combined-rehearsal-K01..K12 (out_K<nn>/<instance>/N<n>/trace.digest.json). Published folder sizes come from `git ls-tree -l` of the same branches.

| Item | XOR3 | ANDOR3 | NOT1 |
|---|---|---|---|
| N0 trace.raw | 1.47–1.85 GB (6 instances + DUPX) | 0.87–1.10 GB (5 + DUPX) | 0.019–0.020 GB |
| noisy round trace.raw | 2.16–2.18 GB (75255 N1–N3) | not measured; estimated 1.3 GB (N0 × the XOR3 noisy/N0 ratio 1.18) | 0.033–0.034 GB |
| extract/ per round (kept) | ~0.08 GB (75255: 0.334 GB for 4 rounds) | ~0.04 GB | ~0.005 GB |
| inv/ (kept) | 0.014 GB | none | 0.008 GB |
| D/, seal/, N<n> records (kept) | < 0.005 GB | < 0.005 GB | < 0.001 GB |

REHEARSAL13.md:40-46 gives 1.2 GB per XOR3 N0 raw, 2.7 GB per noisy round and ~9 GB for an XOR3 original kept with room. Those figures come from an earlier deck. Rehearsal 1 measures 1.85 and 2.18 GB at most, so an XOR3 keep_raw original is 1.85 + 3 × 2.18 = 8.4 GB.

Not published, so NOT measured from the records: the kernel build (OUTROOT/kernel_build, the Lean .olean files), the PDK links, the D/ session logs, and the run folders' session.log. They are measured on the step-5 development case, before the freeze.

### 11.2 What stays on disk

The frozen chain decides this, and launch_v5.py does not change it. After each completed comparison, `after_comparison` writes the extract and then deletes the raw. The raw is KEPT:
- for every keep_raw instance (all rounds of it, as REHEARSAL13.md notes);
- for every comparison that does not agree (a refuted round keeps its raw);
- for an extract that fails;
- for U when U fails;
- for every duplicate.

### 11.3 The per-machine peak estimate

`estimate_peak(plan)` in launch_v5.py, in GB, from the sizes of §11.1 (the maxima):
- transient: the raws of the steps that can run at once. With 4 cores and at most 2 XOR3, that is 2 × 2.18 + 2 × (the largest other noisy raw) at most;
- kept, certain: the extracts and inv/ of every instance, plus the keep_raw originals (8.4 GB per XOR3 original, about 5 GB per ANDOR3 original), plus every duplicate's N0 raw;
- kept, contingent: a refuted round keeps its raw. The estimate counts the plan's XOR3 and ANDOR3 instances at the yield lot's refutation-free rate as zero. It ALSO reports a worst case where every eligible XOR3 instance of the machine keeps N0 + 3 noisy raws (8.4 GB each);
- fixed: the kernel build, the PDK and the logs, from the step-5 measure.

Example, a machine with one XOR3 keep_raw original and one XOR3 duplicate:
- 8.4 GB (original) + 1.85 GB (duplicate) + about 7 GB transient + about 4 GB of extracts for 12 instances: about 21 GB before the fixed part;
- every further refuted XOR3 instance adds up to 8.4 GB;
- rehearsal 1's DISK_AT_LAUNCH.json showed 51.3–58.4 GB free on the machines (K01, K06, K08, K12), against disk_launch_gb = 40 and the guard at 20 GB.

### 11.4 The session allowance: a bounded proof

A cloud session's writable disk is a fixed allowance per session, and `df` can mislead: a low Used with Avail at 0 means the allowance is spent. The full allowance is NOT measured, because the test session's permission layer refused a fill-until-full probe as destructive. Instead a BOUNDED proof is made once, on the environment test session, after the install and before its envcheck and chain check:
- `probe-allowance DIR CAP_GB` writes CAP_GB in 1 GB files (1 GB = 10^9 bytes), fsyncing each, then deletes them;
- CAP_GB = the plan's estimated peak + guard + a margin (45 GB on the test session);
- it records start, end, bytes written, df before and df after the deletion;
- the file says "at least X GB writable, proven at <time>", with X = the bytes actually written. It is a lower bound, not the allowance.

The batch's launch reads X from that pinned file, never from df.

### 11.5 Logging

- Before every step: free space by `shutil.disk_usage` on the OUTROOT and the bytes of the OUTROOT. Both go to the journal and to RUNS_TABLE.tsv (columns free_gb_before and outroot_gb_before).
- At the end of every step: the same two numbers again.

### 11.6 Guard behaviour

- **At start:** launch_v5.py refuses to START a batch if `estimate_peak(plan)` (the certain part, plus transient, plus fixed) + the guard (disk_guard_gb = 20) exceeds X, the proven writable space of §11.4. The refusal names the numbers. The worst case of §11.3 is reported beside it, and does not refuse.
- **During the run:** the frozen guard (`Machine.guard`: no new step below disk_guard_gb; C<n> exempt; nothing deleted) is kept. launch_v5.py adds a soft margin above it, at guard + the largest noisy raw of the plan (20 + 2.18 GB for a plan with XOR3):
  - below the soft margin, noisy rounds are DEFERRED first: they wait, and do not start. N0 steps and duplicates still start, so no N0 is sacrificed to a noisy round;
  - below the guard itself (the floor), nothing new starts. Every N0 candidate, own or duplicate, is "held_for_disk" with its cause; every noisy round is "deferred_for_disk" with its cause. A held N0 starts on a later run if space returns. Under "nothing is rerun" a held step has no status entry yet, so it is not lost: it was never started.
  - a job held or deferred stays pending while another job runs (a comparison may free its raw). When nothing runs and nothing can start, it is closed with its cause.
- Every deferral and every stop is written with its cause (free GB, the threshold, the step) in RESULT.json stopped_for_disk and in the journal.
- Nothing is ever deleted automatically except what the frozen chain already deletes after the digest (§11.2).

### 11.7 Tests (added to §8)

- The guard is reached during the noisy phase: the noisy rounds are deferred, a waiting duplicate still starts, and the cause is written.
- The guard is reached before an N0: the N0 does not start, its cause is written, and it starts on a later run once space returns.
- The estimated peak + guard is over the proven writable space: launch refuses at start, naming the numbers.
- The bounded probe writes exactly the cap, records "at least X GB writable, proven at <time>", and deletes its files.
- The soft margin: between guard and guard + noisy raw, an N0 starts and a noisy round does not.
- Nothing is deleted by launch_v5.py: the OUTROOT file list before and after a guard event differs only by files the chain wrote.

## 12. State of the code (launch_v5.py, first version)

- **Written:** launch_v5.py (launch, run, resume, estimate, probe-allowance, commit) and tests/test_launch_v5.py (11 tests, no simulation):
  - the XOR3 limit, on the running loop;
  - duplicates first, and no noisy round before every own N0 is final, on the running loop;
  - the floor holding N0 with its cause;
  - noisy rounds served last for cores;
  - the extra v5 step, with the seal sealing V5/;
  - noisy rounds deferred below the soft margin, then closed with the cause;
  - the seal gate refusing without a pushed seal;
  - the designation read only from the sealed V5 field;
  - the start refusal on the disk estimate;
  - the commit refusal (a path outside the batch).
- **stage_d7 writes V5/, never D/.** It writes V5/prediction.json and leaves D/prediction.json alone. Augmenting D/ in place would trip the frozen "output changed after it was recorded" refusal (campaign.py:600) on any resume. The seal step's argv therefore names V5 in place of D. That is one more listed difference of §3.3.
- **The allowance probe** (`probe-allowance DIR CAP_GB --env-test-session`) is BOUNDED (§11.4). It runs ONLY on the environment test session, after the install and BEFORE its envcheck and chain check. It refuses while ngspice runs. It writes its start and end times, the bytes it wrote, df before, df after deleting its files, and the lower-bound statement.
- **Not yet done:**
  - the §3.3 byte-identity diff. It needs a full test-template run with ngspice, the Lean kernel build and the PDK. This session has ngspice but neither Lean nor the PDK, so the diff runs on the prepared test session;
  - the tests of §8 that need a real run: refusals end to end, resume, the container change, duplicates;
