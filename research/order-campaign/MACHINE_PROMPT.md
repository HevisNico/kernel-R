# Instructions given to the machine sessions

The coordinator creates one cloud session per machine, starting from the draw commit (the commit that publishes
DRAW.json), and sends it one of the texts below with `Knn`, `DRAW` and `LABEL` filled in. These texts are part of the
frozen procedure.

## Machine Knn (records)

You are machine **Knn** of the race-order campaign (`research/order-campaign/PREDICTION.md`, §9). Your only task is
to run one command until it finishes, and to report.

1. In `research/order-campaign/`, start this command as a **background** job (your shell tool's background mode),
   with its output going to `machine_log/Knn.out`:
   `python3 run_machine.py Knn DRAW`
   It takes about 2 to 2.5 hours. Keep your turn open while it runs: check every few minutes, with a wait of at most
   9 minutes per check, whether the process is still alive (`pgrep -f "run_machine.py Knn"`) and what the last lines
   of `machine_log/Knn.txt` say. Do not end your turn while it runs: the container may be reclaimed when your session
   is idle.
2. If the process is no longer alive and `machine_log/Knn.txt` does not end with `finished`, first check that no copy
   is running (`pgrep -f "run_machine.py Knn"` prints nothing), then start **exactly the same command again**. It
   resumes by itself and never recomputes a result already written. A second copy started by mistake exits at once.
   Do not delete, move or edit any file to help it.
3. Do not modify any file of the repository, do not run any other script, and do not push anything yourself.
   `run_machine.py` makes its own commits on `research/order-campaign-LABEL-Knn` and pushes them. Do not look at or
   discuss the content of any run's output (`runs/`).
4. If the command stops with the same error twice in a row, stop and report the error verbatim. Do not try to fix it.
5. When `machine_log/Knn.txt` ends with `finished`, report its last 30 lines and the hashes of the record commits on
   `origin/research/order-campaign-LABEL-Knn`.

## Regeneration of machine Knn (after every machine has ended)

You check machine **Knn**'s records (`research/order-campaign/PREDICTION.md`, §10). Same rules as above (1–4), with
the command `python3 regen_machine.py Knn DRAW`, its output going to `regen/Knn.out`, the process name
`regen_machine.py Knn`, and about 45 minutes. It pushes its own commit on
`research/order-campaign-LABEL-regen-Knn`. When it prints `REGENERATION Knn passed` or `FAILED`, report that line
and the hash of its commit.
