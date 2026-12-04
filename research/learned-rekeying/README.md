# Learned re-keying: the sign of each cell's port gap (development, not preregistered)

Each R cell has two ports, each with its own memory. Two analog quantities sit next to the s/F words of campaign v6
and are not used by them:

- **the gap before writing**: the memory of port 1 minus that of port 2, before any write;
- **the dose gap**: the dose of one write on port 1 minus that on port 2.

This folder studies the sign of the first one, before and after training, as a per-cell bit. In three parts:

1. **Campaign v6's own records**, with no new simulation ([`campaign_gaps.py`](campaign_gaps.py) →
   [`CAMPAIGN_GAPS.json`](CAMPAIGN_GAPS.json)).
2. **25 new network runs** on 4 v6 instances, with the training calendar changed (order, function learned, ports
   trained). Every bit was predicted from the instance's v6 calibration only, and the predictions were hashed
   before the runs ([`PLAN.md`](PLAN.md), [`PREDICTIONS.json`](PREDICTIONS.json)). The order rests on a declared
   timestamp (`PREDICTIONS.written_at`): predictions and results were committed together, so git cannot show it.
3. **An adversary who watches every spike and its timing**, in the v6 records ([`leakage.py`](leakage.py) →
   [`LEAKAGE.json`](LEAKAGE.json)).

Results: [**REPORT.md**](REPORT.md). An extension to 17 instances, noise seeds, temperatures and process corners is
prepared in [`ext/`](ext/README.md). Nothing here is preregistered in the sense of the campaigns: there is no
preregistration commit, and the four instances were chosen on their calibration.

## Files

| File | What it is |
|---|---|
| [`campaign_gaps.py`](campaign_gaps.py) | Part 1: reads every instance's stage D and N0 to N3 records from the `evidence/campaign-v6-K01` … `K15` branches and computes sections A to E of the report |
| [`leakage.py`](leakage.py) | Part 3: what an outsider who sees every spike and its timing learns about the bits, from the v6 noiseless runs → [`LEAKAGE.json`](LEAKAGE.json) |
| [`predict.py`](predict.py) | The prediction of each cell's final gap and sign, per variant, from the v6 calibration only (stage D: `scans.u0`, `scans.D`, the words) |
| [`variant_run.py`](variant_run.py) | One network run: v6's stage N (`controls4.stagen`, unchanged), with `noise2.train_and_test` replaced in that process by a variant calendar |
| [`batch.py`](batch.py) | The 25 runs, at most 4 at a time, resumable |
| [`compare.py`](compare.py) | Every run against `PREDICTIONS.json` (refuses if its sha256 changed) → [`RESULTS.json`](RESULTS.json) |
| [`specs/xnor3.json`](specs/xnor3.json) | XOR3's network (same cells, same gates, same inverters) trained for `x0 xnor x1` |
| `PREDICTIONS.json`, `.sha256`, `.written_at` | The predictions, their hash and the time they were written (17:31:27 UTC; first run started 17:32:18 UTC) |
| `runs/<instance>_<variant>_N<round>/` | Per run: `noisy_record.json` (v6's record format), `trace.digest.json` (sha256 of the 1.6 GB `trace.raw`, not kept), `driver.log` |

In the 25 committed records, `experiment.spec` is the absolute path of the spec on the machine where the run was
made (for `xnor`, a copy of [`specs/xnor3.json`](specs/xnor3.json)); `variant_run.py` now records the path relative
to the repository.

No file of the repository is changed. The v6 network code is imported from [`../layered-networks`](../layered-networks/README.md)
at its current state; `controls4.py`, `noise2.py`, `noise3.py`, `run.py`, `session.py`, `deck.py` and `spec.py` are
byte-identical to those of the v6 noise tree `458bc7a6`.

## Environment

As for campaign v6 ([temperature study](../temperature-study/README.md) gives the same list): Python 3.13.18,
numpy 2.3.5, ngspice 42 (Ubuntu 24.04 `ngspice 42+ds-3build1`, `/usr/bin/ngspice` sha256 `820658317b0b5403…`, the
value pinned in `layered-networks/config.json`), the SKY130 models at `1232782c` in `research/circuit/pdk`
([`fetch_pdk.sh`](../circuit/fetch_pdk.sh)). Lean is not needed. A noisy run builds the noise shim with gcc.

Check of the environment: the replay `XOR3_10738_ref_N0` is identical, field by field, to v6's N0 of that instance
(cost and seal aside), and so is a replay of `NOT1_18167`'s N0 run while setting up.

## Reproduce

```sh
cd research/learned-rekeying
python3 -I campaign_gaps.py                      # part 1, about 3 min (fetches the 15 evidence branches)
python3 -I predict.py PREDICTIONS.json XOR3_87342 XOR3_63563 XOR3_15785 XOR3_10738   # same bytes as committed
python3 -I batch.py runs                         # part 2, about 4.5 h on 4 cores; 1.6 GB of trace per run
python3 -I compare.py runs RESULTS.json
```
