# Instructions given to the machine sessions

The coordinator creates one cloud session per machine, starting from the draw commit (the commit that publishes
DRAW_<LABEL>.json), and sends it one of the texts below with `Knn`, `LABEL` (lower case), `P8` (the first 8 hex digits of the publishing
commit) and, for the regeneration, `CUTOFF` (the cutoff commit) filled in. These texts are part of the
frozen procedure.

## Machine Knn (records)

You are machine **Knn** of the race-order campaign (`research/order-campaign/PREDICTION.md`, §9). Your only task is
to run one command until it finishes, and to report.

0. Setup, from the repository's root, only what is missing: the simulator and the compiler of the noise shim
   (`command -v ngspice || (apt-get update -qq && apt-get install -y -qq ngspice)`,
   `command -v gcc || (apt-get update -qq && apt-get install -y -qq gcc)`) and the
   SKY130 models
   (`[ -d research/circuit/pdk ] || (cd research/circuit && sh fetch_pdk.sh)`). Change nothing else. The machine
   check of step 1 verifies the simulator's SHA-256 and the models' commit; if they differ it stops the machine.
1. In `research/order-campaign/`, start this command as a **background** job (your shell tool's background mode),
   with its output going to `machine_log/Knn.out` (first `mkdir -p machine_log`: the folder may not exist yet):
   `python3 run_machine.py Knn DRAW_LABEL.json` (the file name in upper case, e.g. `DRAW_CAMPAIGN.json`)
   It takes about 3 hours. Keep your turn open while it runs: check every few minutes, with a wait of at most
   9 minutes per check, whether the process is still alive (`pgrep -f "[r]un_machine.py Knn"`; the brackets keep the check from matching its own command line) and what the last lines
   of `machine_log/Knn.txt` say. Do not end your turn while it runs: the container may be reclaimed when your session
   is idle.
2. If the process is no longer alive and `machine_log/Knn.txt` does not end with `finished`, first check that no
   process of the campaign is left (`pgrep -f "[r]un_machine.py|[c]alib_order.py|[r]un_instance.py|[o]rdrive.py|[r]egen_machine.py|[n]gspice"`
   prints nothing; if something is left, wait for it to end, checking every few minutes), then start **exactly the
   same command again**. It
   resumes by itself and never recomputes a result already written. A second copy started by mistake exits at once.
   Do not delete, move or edit any file to help it.
3. Do not modify any file of the repository, do not run any other script, and do not push anything yourself.
   `run_machine.py` makes its own commits on `research/order-campaign-LABEL-P8-Knn` and pushes them. Do not look at or
   discuss the content of any run's output (`runs/`).
4. If the command stops with the same error twice in a row, stop and report the error verbatim. Do not try to fix it.
5. When `machine_log/Knn.txt` ends with `finished`, report its last 30 lines and the hashes of the record commits on
   `origin/research/order-campaign-LABEL-P8-Knn`.
6. If the coordinator tells you that the machines' phase has ended (the cutoff), stop the command and report the
   last 30 lines of `machine_log/Knn.txt`; do not start it again.

## Regeneration of machine Knn (after every machine has ended)

You check machine **Knn**'s records (`research/order-campaign/PREDICTION.md`, §10). Same rules as above (0–4), with
the command `python3 regen_machine.py Knn LABEL CUTOFF`, its output going to `regen/Knn.out` (first `mkdir -p regen`), the process check
`pgrep -f "[r]egen_machine.py Knn"`, and about 1 hour (more if the machine has runs that did not complete). It pushes its own commit on
`research/order-campaign-LABEL-P8-regen-Knn`. When it prints `REGENERATION Knn passed` or `FAILED`, report that line
and the hash of its commit.
