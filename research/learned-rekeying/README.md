# Learned re-keying: the sign of each cell's port gap (development, not preregistered)

## In short

- **The question.** Each R cell has two ports, each with its own memory. Fabrication leaves the two memories slightly
  unequal, and the sign of that gap is a per-cell bit. Training writes into the memories and can change the bit. Could
  that give a key that its owner renews by training the chip again ("learned re-keying")?
- **What was found**, in SKY130 transistor-level simulation:
  - the bit is stable under the injected noise, and barely moves from −40 °C to 85 °C or across process corners;
  - training changes it exactly as computed from the cell's calibration;
  - so re-keying gives **no new key**: whoever holds the calibration computes every "new" bit, and a standard key
    derivation function over the fabrication bits does as much.
- **Status.** Closed. The extension was stopped early by the repository owner's decision, once its answer had closed
  this angle; the effort moved to a key decided by noise, studied separately.

Read [**REPORT.md**](REPORT.md): its first section is a plain summary, and "Why the campaign stopped early" explains
the stop and what it cost.

## What is in this folder

Two studies, each with its plan written before its runs:

1. **The first study** (3 December 2026), files at the top of this folder:
   - campaign v6's own records, with no new simulation ([`campaign_gaps.py`](campaign_gaps.py) →
     [`CAMPAIGN_GAPS.json`](CAMPAIGN_GAPS.json));
   - 25 new network runs on 4 v6 instances, with the training calendar changed (order, function learned, ports
     trained). Every bit was predicted from the instance's v6 calibration only, and the predictions were hashed before
     the runs ([`PLAN.md`](PLAN.md), [`PREDICTIONS.json`](PREDICTIONS.json)). The order rests on a declared timestamp
     (`PREDICTIONS.written_at`): predictions and results were committed together, so git cannot show it;
   - an outsider who watches every spike and its timing, in the v6 records ([`leakage.py`](leakage.py) →
     [`LEAKAGE.json`](LEAKAGE.json)).
2. **The extension** (4 December 2026), in [`ext/`](ext/README.md): 17 instances with three noise seeds, then ten
   conditions of temperature and process corner, then an attacker who can switch training on. Run on 16 cloud
   workers; stopped early by decision.

Nothing here is preregistered in the sense of the campaigns: there is no preregistration commit, and the instances
were chosen on their calibration.

## Files of the first study

| File | What it is |
|---|---|
| [`campaign_gaps.py`](campaign_gaps.py) | Part 1: reads every instance's stage D and N0 to N3 records from the `evidence/campaign-v6-K01` … `K15` branches and computes sections A to E of the report |
| [`leakage.py`](leakage.py) | Part 3: what an outsider who sees every spike and its timing learns about the bits, from the v6 noiseless runs → [`LEAKAGE.json`](LEAKAGE.json) |
| [`keystats.py`](keystats.py) → [`KEYSTATS.json`](KEYSTATS.json) | bias, abstentions and entropy of the bits, and the distance between chips, from the v6 records (no new simulation) |
| [`rekey_design.py`](rekey_design.py) → [`REKEY_DESIGN.json`](REKEY_DESIGN.json) | how often a training choice changes a bit, and the entropy left once the choice is known, per cell type, from the v6 calibration (no new simulation) |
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

No file of the repository outside this folder is changed, except one row in [`../README.md`](../README.md). The v6
network code is imported from [`../layered-networks`](../layered-networks/README.md) at its current state;
`controls4.py`, `noise2.py`, `noise3.py`, `run.py`, `session.py`, `deck.py` and `spec.py` are byte-identical to those
of the v6 noise tree `458bc7a6`.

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

The extension's numbers are recomputed from its committed records with three commands, given in
[`ext/README.md`](ext/README.md).
