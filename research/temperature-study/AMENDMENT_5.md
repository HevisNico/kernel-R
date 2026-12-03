# Temperature study: amendment 5

**Status: development, not a preregistered campaign.** This amendment corrects `ARMA4.sh` (amendment 4) before it
has run anywhere. It adds `ARMA4_2.sh`, which replaces `ARMA4.sh`, and states three points that amendment 4 left
implicit. No other file changes.

## 1. The defect in ARMA4.sh

`ARMA4.sh` copied `tchain.py` beside `tchain2.py`, in `WORK/a4tools`, and `tchain2.py` imported that copy. But
`tchain.py` locates `krwrap.py` from its own folder (`HERE`). At every temperature other than 27 °C, each step is run
through `HERE/krwrap.py`, and that file is not in `WORK/a4tools`. So the first step, "deck", would have failed at 0,
60 and 85 °C for every ANDOR3 instance. The chain would have stopped, with exit code 0, and the A4 step names would
have been used up.

The independent review found this by reading the code and reproducing the call, before any launch. `ARMA4.sh` is
never run. Its guard-only test could not show the defect, because it runs no step.

## 2. ARMA4_2.sh

`ARMA4_2.sh` is `ARMA4.sh` with these changes:

- **No copy of `tchain.py`.** `tchain2.py` is run with `PYTHONPATH` set to the worker's own `research/temperature-study`.
  `import tchain` then resolves to the worker's guarded `tchain.py`, `tchain.HERE` is that folder, and `krwrap.py` is
  found there. The guard refuses to run if a copy of `tchain.py` sits beside `tchain2.py`. It checks `ARMA4_2.sh`,
  `AMENDMENT_4.md`, `AMENDMENT_5.md` and `tchain2.py` (one commit each), and that the executed script is the committed
  `ARMA4_2.sh`.
- **The records exclude `blocks.spice` and `.spiceinit`,** as `RUNBOOK_2.sh` does.
- **It refuses to run while any `RUNBOOK_2.sh` is running in the same `WORK`.** Such a run uses the same clone and
  branch, and two scripts committing and pushing at once could make a seal push fail.

`tchain2.py` is unchanged.

## 3. Before the first counted run

Before running `ARMA4_2.sh` on an instance, the first ANDOR3 worker runs one real A4 chain at one temperature
(60 °C) in a scratch folder outside the instance's folders, until stage D has started. Stage D does not start unless
the deck step succeeds. It also runs one call of `tchain.py n0` with `require_barrier=1` on that scratch folder,
which must be refused by the barrier. Both outputs are reported, and the scratch folder is never committed and never
counted.

## 4. Points that amendment 4 left implicit

- **Redoing arm A is an exception to the plan's section 4**, which says a not-completed run is never rerun. It is
  acceptable for two reasons:
  - the cause is the chain's argument, not the simulator;
  - in the first attempt no network run at T took place, because N0 was refused by the barrier, so each A4 prediction
    is still sealed and pushed before its run.
- **A check for the report:** for each ANDOR3 pair (instance, T), whether stage D of the A4 run gives the same
  `record_core_sha256` as stage D of the first attempt. This is expected, since stage D does not read the inverter
  file when there is no front inverter. If it does not hold, the report says so.
- **`final_t.py` has three commits:** 7a62afa4, 757eea46 and feab94e6. The last one was made after the ANDOR3 defect
  was seen on W07, not after reading counted records. It changes only which folder is read for ANDOR3's arm A. The
  report cites the final commit and says this.
