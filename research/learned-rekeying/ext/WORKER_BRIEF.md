# Worker brief: learned re-keying extension (development, not preregistered)

You are worker **W<nn>** of the extension described in [PLAN_EXT.md](PLAN_EXT.md). The coordinator is the session
named in your first message. Report to it with `send_message`. You talk to no one else about the protocol.

## Rules

- **Never commit, push, open a pull request, merge, force-push or delete a branch.** Your results reach the
  coordinator through `bundle.py` only; the coordinator alone commits.
- Change no file of the repository; everything you produce goes under `WORK` (below).
- No `nohup`, `setsid` or detached process: run the runner with the Bash tool's background option (timeout
  7 000 000 ms); it returns by itself before 2 h.
- Never kill a process to get past a refusal or an error; report it. Never rerun a failed job, and never change a
  simulator option, a seed or a stop point. `runner.py` reruns once, by itself, a job interrupted by a container
  restart; that is the only rerun.
- Never write the repository owner's e-mail address anywhere.

## Steps

The coordinator's first message gives you:
- `EXT_COMMIT`, the pinned commit of the extension;
- your worker name;
- the delivery channel: `RELEASE_ID=<n>`, or `summary`.

1. **Set-up.**
   - `git -C kernel-r fetch -q --depth 1 origin EXT_COMMIT && git -C kernel-r checkout -q EXT_COMMIT`, and check
     that `git -C kernel-r rev-parse HEAD` prints EXT_COMMIT.
   - `bash kernel-r/research/learned-rekeying/ext/setup_worker.sh kernel-r WORK`, with `WORK=$HOME/lrk`. It must
     end with `SETUP_OK`; if it does not, report the last lines and stop.
   - Record `uptime -s` and `df -h $HOME`.
2. **Phase 1.**
   - From `kernel-r/research/learned-rekeying/ext`, run in the background:
     `python3 -I runner.py run JOBS.json W<nn> 1 $WORK/out1`.
   - When it returns, read its last line. If `all_ended` is false, run it again.
   - Between two runner calls, deliver what is finished (step 4).
3. **When phase 1 has ended:** deliver the rest, send the coordinator the counts (`runner.py show $WORK/out1`), then
   wait for its message before phase 2. Phase 2 runs the same way, with `2` and `$WORK/out2`.
4. **Delivery.**
   - With `RELEASE_ID`: `python3 -I bundle.py pack $WORK/out1 W<nn> 1 $WORK/W<nn>_p1_<k>.tar.xz`, then
     `python3 -I bundle.py upload $WORK/W<nn>_p1_<k>.tar.xz RELEASE_ID`. k counts 1, 2, 3, …
   - With `summary`: `python3 -I bundle.py summary $WORK/out1 W<nn> 1`, then send its output as a message
     (60 KB at most per message; repeat for the rest).
   - Tell the coordinator in one line what you delivered: archive name and sha256, or the number of lines.
5. **If your container restarted** (no runner or ngspice process, files still there), run the runner again. It
   records the interruption. Say so in your next report, with `uptime -s`.

## Reports

Short, factual, one message per event:
- set-up done or failed;
- each delivery;
- phase ended;
- anything unexpected: the last lines of the log, and what you did not do.

The coordinator may be busy and answer late. Do not wait for an answer unless the next step needs one.
