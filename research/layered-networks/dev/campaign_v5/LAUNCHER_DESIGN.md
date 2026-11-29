# Plan v5, step 4: the single launcher (design, development only)

The launcher is a new file, `launch_v5.py`, written next to campaign.py. campaign.py's measuring chain (stage_d6, indeck_noise4, sealpush2, controls4, compare_d2) is called unchanged. This note fixes what the launcher does, in order, and names the one design choice left open.

## The open choice: who runs the steps

campaign.py runs every instance of a machine at once, limited only by its core budget (campaign.py:1013, :512-531). Its chain also stops the noisy rounds when N0 fails and selects them by room_K3 (campaign.py:678-693, :1025-1028). Plan v5 needs at most 2 XOR3 instances at once, and N1–N3 for every K0-eligible instance whatever N0 gave. Neither fits inside campaign.py without changing it.

- **Option A (recommended): launch_v5.py runs the steps itself.**
  - It takes the steps from `campaign.py steps` (campaign.py:1125-1175). That no-run mode prints every step as campaign.py would start it: argv, cwd, env, outputs, time limit and cores.
  - campaign.py stays unchanged and pinned.
  - analysis.py reads campaign.py's OUTROOT layout: status.json, RESULT_INSTANCES.json, INSTANCES_DONE, SHA256SUMS, DONE and ENV.json (analysis.py:107-120, :256-263, :353-356). So launch_v5.py must write the same layout, byte-compatible, or analysis.py must learn a second layout.
  - The equivalence is testable: run both drivers on a test template and compare the folders.
- **Option B: a new campaign driver file**, a copy of campaign.py with the changes.
  - It is simpler to make right.
  - It is a second copy of about 1 200 lines to freeze and review.

Both need the same analysis changes for the noise report (DESIGNATED / FINISHED / COMPARED, with causes).

## What launch_v5.py does, in order

1. **Freeze.**
   - It takes the freeze id, a full 40-hex commit, and places the freeze as a clean detached worktree at that commit.
   - It verifies every file of FREEZE_PINS.json against its sha256 in that worktree, reusing the rule of campaign.py:182-205.
   - Any mismatch, an untracked .py/.json, or a dirty tree: refusal, and nothing starts.
2. **Inventory.**
   - It records hostname, `uptime -s`, nproc and UTC time in the batch log. This is the line the OPS_NOTEs had to add by hand.
3. **Blocking checks before the first run:**
   - `envcheck_layered4.py check` must say ok;
   - the chain check, XOR3_88529 case 3: dev/rehearsal1/replay/replay.py of the freeze on the published instance folder;
     - replay.json must be byte-identical to the published one (sha256 468b166c…);
     - the raw, with its Date line replaced by the published one, must be f7ae92bc… (runs/RAW_SHA256SUMS.txt);
   - both results are written to the batch folder (CHECKS.json) with their times;
   - either one failing: refusal, and nothing starts.
4. **Run list.**
   - It reads the sealed run list file (the batch's part of the sealed plan).
   - It checks every date in it as integer ns before the start: no float, every T on the 400 ns grid at offset 100, and dates increasing.
   - The list's sha256 goes into the log.
5. **Detached launch.**
   - `setsid nohup` of its own `run` mode, the same way campaign.py:1071-1080 does it.
   - It writes a ps proof before the first run: the runner's pid, sid and pgid, and the calling shell's sid, which must differ.
   - The runner itself writes a second ps proof at about 2 min (`ps -o pid,ppid,sid,pgid,etime,cmd --sid SID`).
6. **Scheduling.**
   - At most 2 XOR3 instances in flight at once. Other tags follow the core budget.
   - N1–N3 are submitted for every instance that the seal designates. With the plan's 15:20Z rule, that is every K0-eligible instance at seal time. They are submitted independently of N0's outcome.
   - A round that cannot start or finish is written with its cause.
7. **Container watch.**
   - Before each step the runner reads `uptime -s` again.
   - A change means the container was recreated. The runner then:
     - stops starting steps;
     - writes CONTAINER_CHANGED.json (old value, new value, time);
     - reruns step 3's checks;
     - resumes only after an explicit `resume` once they pass.
   - Steps that were running are marked "interrupted, container recreated".
8. **Skip markers.**
   - A step whose outputs exist and match its recorded sha256 is skipped on resume, and the skip is logged.
   - A step with partial outputs is not skipped: it is logged and redone in a fresh folder.
9. **Batch layout and commit.** One layout, the same on every machine:
   - `<batch>/SHA256SUMS`;
   - `RUNS_TABLE.tsv` (instance, step, start and end in UTC, rc, cpu_s, wall_s);
   - `CHECKS.json`;
   - `OPS_NOTE.txt`, pre-filled: machine, uptime -s, both ps proofs, the checks, and "no symbol or latch was read from any record by the launcher";
   - the run folders.
   - The launcher makes one commit.
   - It refuses to commit if any staged path lies outside `<batch>/`.
   - It never pushes. Pushing stays a manual step.
10. **Seed moves.**
    - One pure function, `move_plan(state, order, now)`, lives in a module that launch_v5.py and analysis.py both import.
    - Checks happen at fixed times, every 30 min from the batch start.
    - A seed moves only if no part of its chain (deck, inverters, D, N) has started on its home machine, and only once.
    - It goes to the first machine that has finished, in the fixed machine order.
    - The move is written and published before the first run on the host. The host reruns step 3 before taking it.
    - If this module is not frozen with the rest, there are no moves, and a lost machine's seeds are "not executed".

## Tests to write (independent test cases)

- A pins mismatch, a dirty tree, and an untracked .py: each refuses.
- envcheck fails, the chain check differs by one byte, and the raw differs only in its Date line (passes).
- A run list with a float date, an off-grid T, and decreasing dates: each refuses.
- A third XOR3 never starts while two are running.
- N0 fails: N1–N3 still start.
- uptime -s changes between two steps: the runner stops, the checks rerun, and nothing starts before resume.
- Skip on resume with matching outputs; no skip with partial outputs.
- A commit attempt with a staged path outside the batch is refused.
- move_plan:
  - a started chain never moves;
  - a seed moves only once;
  - the first finished machine in order takes it;
  - the launcher and analysis.py give the same answer on the same state.
