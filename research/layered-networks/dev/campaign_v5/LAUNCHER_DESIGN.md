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
| The K3 budget stops the K0 chain before D (`inv/K3_BUDGET.json` not ok, :685-690). | K3_BUDGET.json is recorded in status.json. It never stops a step. |
| U: per group, after the group's chains, on the first K0-eligible instance (:1029-1033). | Unchanged in rule. launch_v5.py submits it at the same point, with the argv that `steps` prints. |

The noise rule therefore lives in exactly two places: the sealed `designated_noisy` field (written by the stage-D wrapper, §6) and launch_v5.py's scheduler, which reads only that field. analysis.py's noise report (DESIGNATED / FINISHED / COMPARED) reads the same field.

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
| *(new)* uptime -s changed | launch_v5.py, §4 step 7 |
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

### 3.4 Resume after interruption

- **Kept unchanged:** "nothing is rerun, we resume".
  - A step found "running" at a run start becomes "interrupted" and stays so.
  - A step not done (failed, timeout, interrupted, refused) is never started again.
  - Its instance ends there, "not completed".
  - This is the rule `Instance.step` already enforces (campaign.py:605-608).
- **Skip markers** are only that rule's other half: a "done" step whose outputs still match their recorded sha256 is skipped, and a changed output refuses (:600). This replaces my earlier "redo partial outputs in a fresh folder", which is withdrawn.
- **Container recreation** (uptime -s changed):
  - the steps that were running become "interrupted" at the next run, by the same rule;
  - the checks of §4 step 3 rerun before anything starts.
- **Combined with the seed-move rule:**
  - A seed moves only if NO step of its chain has a status entry on its home machine. An interrupted seed has one, so it never moves, and it stays "not completed" at home.
  - A moved seed starts from nothing on the host. Its home folder must not exist, or must be empty.
  - Moves happen only at the fixed 30-min checks.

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
   - launch_v5.py and the v5 modules (arrival_bound.py, eligibility_v5.py, the stage-D wrapper, the move module) are added to FREEZE_PINS.json.
2. **Inventory.** INVENTORY_START via `inventory`, plus hostname. Then UTC time in the batch log.
3. **Blocking checks before the first run, and again after any container recreation:**
   - envcheck_layered4;
   - the chain check XOR3_88529 case 3, using dev/rehearsal1/replay/replay.py of the freeze on the published instance folder:
     - replay.json byte-identical to 468b166c…;
     - raw with the published Date line restored = f7ae92bc… (runs/RAW_SHA256SUMS.txt).
   - The results go to CHECKS.json. A failure means nothing starts.
4. **Run list.** Read from the sealed run list, with every date checked in integer ns (no float; T on the 400 ns grid at offset 100; increasing). Its sha256 goes into the log.
5. **Detached launch.**
   - `setsid nohup` of its own `run` mode (as campaign.py:1071-1080), with DRIVER_PID and DRIVER_PIDS.log.
   - A ps proof before the first run: runner pid, sid and pgid, plus the calling shell's sid, which must differ.
   - A second proof by the runner at about 2 min: `ps -o pid,ppid,sid,pgid,etime,cmd --sid SID`.
6. **Scheduling** per §1.
7. **Container watch.**
   - `uptime -s` is read before every step.
   - On a change, the runner starts nothing more, writes CONTAINER_CHANGED.json (old value, new value, time) and stops.
   - `resume` reruns step 3 before anything starts.
8. **Resume** per §3.4.
9. **Batch layout and commit.** One layout on every machine:
   - `<batch>/SHA256SUMS`;
   - `RUNS_TABLE.tsv` (instance, step, start and end in UTC, rc, cpu_s, wall_s);
   - `CHECKS.json`;
   - `OPS_NOTE.txt`, pre-filled: machine, uptime -s, both ps proofs, the checks, and "no symbol or latch was read from any record by the launcher";
   - the OUTROOT.
   - One commit. It is refused if any staged path lies outside `<batch>/`.
   - launch_v5.py never pushes the batch. Pushing it is a manual step. The seal pushes of §3.6 are sealpush2's, as today.
10. **Seed moves.**
    - One pure function, `move_plan(state, order, now)`, in a module imported by launch_v5.py and by analysis.py.
    - Checks at fixed times, every 30 min from the batch start.
    - A seed moves only if no step of its chain has a status entry, only once, to the first finished machine in the fixed order.
    - The move is published before its first run, and the host reruns step 3.
    - If the module is not frozen, there are no moves, and a lost machine's seeds are "not executed".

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
  - K3_BUDGET not ok does not stop D.
- **Resume:** an interrupted step is never rerun; a done step with a changed output refuses.
- **Container watch:** uptime -s changes between two steps, so the runner stops, and resume reruns the checks first.
- **Commit:** a staged path outside the batch is refused.
- **move_plan:**
  - a seed with any status entry never moves;
  - a seed moves only once;
  - the first finished machine in order takes it;
  - launch_v5.py and analysis.py give the same answer.
- **Seal gate:** N0 does not start before seal_push.json says pushed, nor before the commit is fetched and found public.
- **Duplicates:** the duplicate fetches its seal after the home branch advanced (the efa09019 path).
