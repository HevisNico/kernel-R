# Learned re-keying, extension (development, not preregistered)

Tooling for the two phases of [PLAN_EXT.md](PLAN_EXT.md): phase 1, 17 XOR3 instances with three noise seeds at
27 °C; phase 2, the same instances at ten conditions of temperature and process corner. 16 workers run the jobs; one
coordinator owns the protocol, receives the results and commits them. Workers never commit.

| File | Who runs it | What it does |
|---|---|---|
| [`PLAN_EXT.md`](PLAN_EXT.md) | | the plan, written before any counted run |
| [`WORKER_BRIEF.md`](WORKER_BRIEF.md) | worker | the brief given to each worker session |
| [`setup_worker.sh`](setup_worker.sh) | worker | ngspice 42, numpy, Lean 4.35.0, the frozen v6 trees, the SKY130 models (1.5 min, 7.3 GB) |
| [`jobs.py`](jobs.py) → [`JOBS.json`](JOBS.json) | coordinator | the jobs of both phases and their split over W01 to W16 |
| [`runner.py`](runner.py) | worker | runs the worker's jobs, 4 cores at a time, stops before 2 h, resumable |
| [`condwrap.py`](condwrap.py) | runner | a script run with the deck's temperature and corner overridden (method of `temperature-study/krwrap.py`) |
| [`condchain.py`](condchain.py) | runner | stage D at a condition: `temperature-study/tchain.py`'s chain through `condwrap.py`, decks checked |
| [`predict_cond.py`](predict_cond.py) | runner | the predictions at a condition, from that condition's stage D only |
| [`bundle.py`](bundle.py) | worker | packs finished jobs with a manifest; pushes each archive to the worker's branch of the private transfer repository |
| [`ingest.py`](ingest.py) | coordinator | pulls the archives from the transfer repository, checks and unpacks them |
| [`compare_ext.py`](compare_ext.py) | coordinator | every run against its prediction; stability of the bit against 27 °C, tt |
| [`cornercheck.py`](cornercheck.py) → [`CORNER_CHECK_XOR3_10738.json`](CORNER_CHECK_XOR3_10738.json) | | the mismatch draw is the same in the five corners |
| [`PREDICTIONS_P1.json`](PREDICTIONS_P1.json), `.sha256`, `.written_at` | | phase 1's predictions, from the v6 calibration, hashed before any run |

The first-phase runs use [`../variant_run.py`](../variant_run.py), which now takes `ns=` (the noise seed, FAKEPID).

The [pilot](pilot/README.md), a tooling check that is not counted, ran every step on XOR3_63563 before any counted run.
