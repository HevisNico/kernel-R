# Worker brief: learned re-keying extension (development, not preregistered)

You are worker **W<nn>** of the extension described in [PLAN_EXT.md](PLAN_EXT.md). The coordinator is the session
named in your first message. Report to it with `send_message`. You talk to no one else about the protocol.

## Rules

- **The only commits you make** are those of `bundle.py push`: one commit per archive, on branch `transfer/W<nn>` of
  the private transfer repository HevisNico/Kernel-R-Cryptography, authored as the repository owner, with no
  trailer.
  - The owner confirms this in your thread himself. Make no push before his confirmation is in your thread; until
    then, keep running jobs and say in your reports that delivery waits for it.
  - Never commit or push anything else, anywhere: not in HevisNico/kernel-R, not on another branch. Never open a
    pull request, merge, force-push or delete a branch.
- Change no file of the kernel-R checkout; everything you produce goes under `WORK` (below).
- No `nohup`, `setsid` or detached process: run the runner with the Bash tool's background option (timeout
  7 000 000 ms); it returns by itself before 2 h.
- Never kill a process to get past a refusal or an error; report it. Never rerun a failed job, and never change a
  simulator option, a seed or a stop point. `runner.py` reruns once, by itself, a job interrupted by a container
  restart; that is the only rerun.
- Never write the repository owner's e-mail address anywhere. `bundle.py push` reads the commit identity from the
  kernel-R history itself.

## Stay in the foreground

Never end your turn while a phase is running, or while you wait for the coordinator's phase-2 message.
- Run the runner in the background.
- Wait in the foreground with Bash loops of at most about 570 s per call, for example
  `end=$((SECONDS+560)); until [ $SECONDS -ge $end ] || <a job has ended>; do sleep 20; done`. A job has ended when
  `runner.py show` shows a new "done", "failed" or "not completed".
- After each wait: deliver what is finished, check that the runner still runs, and start it again if it has returned
  with `all_ended` false.

## Steps

Your first message gives you `EXT_COMMIT` (the pinned commit of the extension) and your worker name.

1. **Set-up.**
   - **kernel-R.** Find your kernel-R checkout (`KR`, normally `/home/user/kernel-r`), then
     `git -C $KR fetch -q --depth 1 origin EXT_COMMIT && git -C $KR checkout -q EXT_COMMIT`. Check that
     `git -C $KR rev-parse HEAD` prints EXT_COMMIT.
   - **Transfer repository.** Attach HevisNico/Kernel-R-Cryptography with `add_repo` (access `push`) and clone it to
     `$WORK/transfer`, with `WORK=$HOME/lrk`.
   - **Install.** `bash $KR/research/learned-rekeying/ext/setup_worker.sh $KR $WORK`. It must end with `SETUP_OK`; if
     it does not, report the last lines and stop.
   - Record `uptime -s` and `df -h $HOME`, then report.
2. **Phase 1.**
   - From `$KR/research/learned-rekeying/ext`, run in the background:
     `python3 -I runner.py run JOBS.json W<nn> 1 $WORK/out1`.
   - When it returns, read its last line. If `all_ended` is false, run it again.
   - Deliver (step 4) whenever jobs have finished, also while the runner is running; at least once per runner call.
3. **When phase 1 has ended:** deliver the rest, send the coordinator the counts (`runner.py show $WORK/out1`), then
   wait for its message before phase 2. Phase 2 runs the same way, with `2`, `$WORK/out2` and `work=$WORK`:
   `python3 -I runner.py run JOBS.json W<nn> 2 $WORK/out2 work=$WORK`. Without `work=$WORK` the runner looks for
   the frozen trees in /home/user/work (the coordinator's layout) and every chain fails. The pinned briefs of
   69e814b9 and 5bce44d3 omit it; the coordinator's phase-2 message gives it.
4. **Delivery.** k counts 1, 2, 3, …
   - `python3 -I bundle.py pack $WORK/out1 W<nn> 1 $WORK/W<nn>_p1_<k>.tar.xz`
   - `python3 -I bundle.py push $WORK/transfer W<nn> $WORK/W<nn>_p1_<k>.tar.xz $KR`
   - Tell the coordinator in one line what you delivered: archive name, sha256, commit. If `pack` prints
     `"packed": 0`, there is nothing new.
   - If the push is refused, report the error and keep the archive; do not try another channel.
5. **If your container restarted** (no runner or ngspice process, files still there), run the runner again. It
   records the interruption. Say so in your next report, with `uptime -s`.

## Reports

Short, factual, one message per event:
- set-up done or failed;
- each delivery;
- phase ended;
- anything unexpected: the last lines of the log, and what you did not do.

The coordinator may be busy and answer late. Do not wait for an answer unless the next step needs one.
