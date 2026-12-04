# Learned re-keying, extension (development, not preregistered)

## In short

- **What it is.** The extension of the first study of this folder ([REPORT](../REPORT.md), Part 4): 17 XOR3 instances,
  with three noise seeds at 27 °C (phase 1), at ten conditions of temperature and process corner (phase 2), and against
  an attacker who can switch training on (phase 3). Run on 4 December 2026 by 16 cloud workers and one coordinator.
- **What it found.**
  - Phase 1: without noise, 68 of 68 runs as predicted; noise changed only bits within 0.24 mV of zero.
  - Phase 2: 207 of 240 runs as predicted. 30 of the 33 others missed because a cell needed one more write than
    predicted, never one fewer. The bit after training kept its sign against 27 °C in 295 of 296 comparisons not too
    close to zero.
  - Phase 3: an attacker who can switch training on flipped 1 bit of 68 and pushed 2 more into the margin, in 22
    runs; it broke the circuit's function in every run, so the attack shows.
  - 51 calibrations stopped on simulator start problems, diagnosed in [`diag_solver/`](diag_solver/README.md).
- **How it ended.** Stopped early by the repository owner's decision, once its answer had closed the re-keying angle.
  The reasons and the cost: [REPORT](../REPORT.md), "Why the campaign stopped early". Every change of plan is logged,
  as it was decided, in [PLAN_EXT.md](PLAN_EXT.md), section 7.

## Recompute the numbers

The records are committed in [`records/`](records/README.md). From this folder:

```sh
python3 -I compare_ext.py records JOBS.json /tmp/RESULTS_P12.json      # every run against its prediction (phases 1, 2)
python3 -I summarize_ext.py records /tmp/RESULTS_P12.json RESULTS_EXT.json   # every number the report quotes
python3 -I compare_adv.py /tmp/ADV.json records/W*/P3_*/noisy_record.json   # phase 3, run by run, printed
```

The second command gives [`RESULTS_EXT.json`](RESULTS_EXT.json) byte for byte. Re-running the simulations needs the
workers' set-up ([`setup_worker.sh`](setup_worker.sh)) and about 750 core-hours.

## Files

**Plans and briefs**

| File | What it is |
|---|---|
| [`PLAN_EXT.md`](PLAN_EXT.md) | the plan, written before any counted run; section 7 logs every change, as decided |
| [`ADV_PLAN.md`](ADV_PLAN.md) | phase 3: the attacker, its predictions (written before the runs) and its results |
| [`REKEY_TEST.md`](REKEY_TEST.md) | the re-keying test `mask_or_g0`: predictions committed, not run |
| [`WORKER_BRIEF.md`](WORKER_BRIEF.md) | the brief given to each worker session |

**Predictions** (each written and hashed before the runs it predicts)

| File | What it is |
|---|---|
| [`PREDICTIONS_P1.json`](PREDICTIONS_P1.json), `.sha256`, `.written_at` | phase 1, from the v6 calibration |
| [`PREDICTIONS_P4.json`](PREDICTIONS_P4.json), `.sha256`, `.written_at` | the re-keying test (not run) |
| phase 2 | made by each group from its own calibration ([`predict_cond.py`](predict_cond.py)), hashed in the worker's `STATUS.json` before the group's runs; in `records/` |

**Jobs and running** (workers)

| File | What it does |
|---|---|
| [`setup_worker.sh`](setup_worker.sh) | ngspice 42, numpy, Lean 4.35.0, the frozen v6 trees, the SKY130 models (1.5 min, 7.3 GB) |
| [`jobs.py`](jobs.py) → [`JOBS.json`](JOBS.json), [`JOBS_P2C2.json`](JOBS_P2C2.json) | the jobs of phases 1 and 2 and their split over W01 to W16 (P2C2: chains declared as 2 cores) |
| [`jobs_p3.py`](jobs_p3.py) → [`JOBS_P3.json`](JOBS_P3.json), [`JOBS_P2R.json`](JOBS_P2R.json) | phase 3, dealt in waves; the declared rerun of one chain (cancelled) |
| [`jobs_p2f.py`](jobs_p2f.py) → [`JOBS_P2F.json`](JOBS_P2F.json) | the rerun with the corrected start (cancelled before it ran) |
| [`runner.py`](runner.py) | runs a worker's jobs, 4 cores at a time, returns before the platform's 2 h limit, resumable |
| [`condwrap.py`](condwrap.py) | a script run with the deck's temperature and corner overridden (method of `temperature-study/krwrap.py`) |
| [`condchain.py`](condchain.py) | stage D at a condition: `temperature-study/tchain.py`'s chain through `condwrap.py`, decks checked |
| [`predict_cond.py`](predict_cond.py) | the predictions at a condition, from that condition's stage D only |
| [`fixchain.py`](fixchain.py) | stage D with the corrected start (for the cancelled rerun) |
| [`p2end.py`](p2end.py) | has a worker ended phase 2? (a failed chain leaves its runs pending forever) |
| [`bundle.py`](bundle.py) | packs finished jobs with a manifest, and pushes each archive to the worker's branch of the private transfer repository |

**Analysis** (coordinator)

| File | What it does |
|---|---|
| [`ingest.py`](ingest.py) | pulls the archives from the transfer repository, checks them against their manifests and unpacks them |
| [`compare_ext.py`](compare_ext.py) | phases 1 and 2: every run against its prediction; the bit at each condition against 27 °C, tt |
| [`compare_adv.py`](compare_adv.py) | phase 3: writes, bits, tests and order independence of each attacker run |
| [`compare_p4.py`](compare_p4.py) | the re-keying test's judge (not used: the test was not run) |
| [`summarize_ext.py`](summarize_ext.py) → [`RESULTS_EXT.json`](RESULTS_EXT.json) | every number the report quotes, from `compare_ext.py` and `compare_adv.py` |

**Checks and diagnostics** (not counted)

| File | What it is |
|---|---|
| [`pilot/`](pilot/README.md) | tooling check of phases 1 and 2 on XOR3_63563, before any counted run |
| [`pilot_adv/`](pilot_adv/README.md), [`adv_dry.py`](adv_dry.py) | tooling check of phase 3 on XOR3_63563; dry run of the attacker's calendar without SPICE |
| [`cornercheck.py`](cornercheck.py) → [`CORNER_CHECK_XOR3_10738.json`](CORNER_CHECK_XOR3_10738.json) | the mismatch draw is the same in the five corners |
| [`diag_cond/`](diag_cond/README.md) | a control at 27 °C, tt through the condition wrapper reproduces campaign v6 exactly |
| [`diag_solver/`](diag_solver/README.md) | why 51 calibrations stopped: the simulator's start, and the fixes; also the one-more-write offset |

Phase 1's runs use [`../variant_run.py`](../variant_run.py), which takes `ns=` (the noise seed, FAKEPID).
