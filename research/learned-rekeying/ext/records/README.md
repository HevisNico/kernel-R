# Records of the extension

Everything the 16 workers delivered, as unpacked by [`ingest.py`](../ingest.py) `pull` from the private transfer
repository (HevisNico/Kernel-R-Cryptography, one branch `transfer/W<nn>` per worker, one commit per archive). Each
archive was checked against its manifest of sha256 before it was unpacked. [`INGESTED.json`](INGESTED.json) lists
every archive with its sha256, its branch and its jobs.

Not included: the pilot's test archive (W00, a tooling check, not counted; see [`../pilot/`](../pilot/README.md)), and
each run's 1.6 GB `trace.raw`, deleted after the run. Its sha256 stays in `trace.digest.json`.

## Layout

`W<nn>/` is one worker.

| Path | What it is |
|---|---|
| `P1_<instance>_<variant>_N<round>/` | a phase-1 run: `noisy_record.json` (campaign v6's record format), `trace.digest.json`. Round 0 is without noise; rounds 1 to 3 use noise seed 100·S + 49 + round |
| `P2_<instance>_T<temp>_<corner>/chain/` | a phase-2 calibration (stage D) at the condition: `steps.json` (the state of each step), `D/record.json`, `D/prediction.json`, the inverter gate, `COND_CHECK.json` (every deck carries the condition), `WRAP_LOG.jsonl` |
| `P2_<instance>_T<temp>_<corner>/PREDICTIONS.json`, `.sha256` | the predictions from that calibration only, and their hash (also recorded under `_predictions` in the worker's `STATUS.json` before the group's runs) |
| `P2_<instance>_T<temp>_<corner>/<variant>/`, `<variant>.WRAP_LOG.jsonl` | a phase-2 run (`ref`, `mask_or_g1`, `mask_out`), and the log of the condition wrapper |
| `P3_<instance>_<variant>/` | a phase-3 attacker run (`adv_off_a`, `adv_off_b`) |
| `bundles/<archive>/` | each archive's `MANIFEST.json` (sha256 of every file) and `STATUS.json` (the runner's state of every job when it was packed) |
| `logs/` | the runner's log of each job |

`T27` is 27 °C and `Tm40` is −40 °C. A job that failed keeps whatever it wrote before failing; a job never run has no
folder.
