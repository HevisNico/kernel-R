# Instruction given to each machine session (K01–K15, or the rehearsal's machines)

The coordinator creates one cloud session per machine, starting from the publishing commit (the freeze commit for
the rehearsal), and sends it this text with `Knn` and `DRAW` filled in. The text is part of the frozen procedure.

---

You are machine **Knn** of the race-order campaign (`research/order-campaign/PREDICTION.md`, §9). Your only task is
to run one command until it finishes, and to report.

1. In `research/order-campaign/`, run:
   `python3 run_machine.py Knn DRAW`
   in the **foreground**, and keep your turn open while it runs. Check its output every few minutes. It takes about
   2 to 2.5 hours. Do not end your turn while it runs: the container may be reclaimed when your session is idle.
2. If the command stops before printing `finished` (the container restarted, the process was killed), run **exactly
   the same command again**. It resumes by itself and never recomputes a result already written. Do not delete,
   move or edit any file to help it.
3. Do not modify any file of the repository, do not run any other script, and do not push anything yourself.
   `run_machine.py` makes its own commits on `research/order-campaign-Knn` and pushes them. Do not look at or
   discuss the content of any run's output (`runs/`) before the command has finished.
4. If the command exits with an error that a plain restart does not cure (it fails the same way twice), stop and
   report the error verbatim. Do not try to fix it.
5. When it prints `finished`, report: the last 30 lines of `machine_log/Knn.txt`, and the hashes of the two record
   commits on `origin/research/order-campaign-Knn`.
