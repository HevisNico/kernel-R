# Adversary test 2: pilot on XOR3_63563 (tooling check, development, not preregistered)

Plan and predictions: [../ADV_PLAN.md](../ADV_PLAN.md), written before any adversary run finished. One instance, no
noise. It checks the tooling; the plan does not count it as a result.

| Folder | What it holds |
|---|---|
| `adv_replay/`, `adv_off_a/`, `adv_off_b/` | the third attempt (09:28 UTC, `variant_run.py` at a2e9d678): `noisy_record.json`, `trace.digest.json` (the 3.8 to 5.4 GB traces were deleted), `run.log` |
| `<variant>.failed1/` | the second attempt: training completed, then a code error at the first adversary slot (ADV_PLAN.md, Pilot log) |
| `<variant>.interrupted1.log` | the first attempt, stopped by a container restart during training |
| `RESULTS.json` | `python3 -I compare_adv.py RESULTS.json adv_replay/noisy_record.json adv_off_a/noisy_record.json adv_off_b/noisy_record.json` |

## What the third attempt shows, against the predictions

Training is the campaign's in all three runs: the words are those predicted for `ref` in `PREDICTIONS_P1.json`.

| Prediction | Observed |
|---|---|
| `adv_replay` writes nothing; bits and function kept | 0 writes in 10 slots; every gap unchanged within 1 uV; tests 0110 (XOR) |
| `adv_off`: writes only on the single-pulsed port of the two `both` cells (11: c1_0 port 1, c1_1 port 2; 00: c1_0 port 2, c1_1 port 1) | 32 writes in each order, all on those four ports, each under the predicted pattern; none on c2_0 (`or`) or c3_0 (`out`) |
| each write lowers a memory by one dose; none goes up | every drop 2.698 to 2.706 mV; 0 upward changes |
| the writes stop by themselves | each of the four ports wrote on its first 8 exposures and on none of the 2 that followed |
| the end state is the same in both orders | largest difference of any memory between the two orders: 0.7 uV; same bits |
| not predicted in number: writes per port; the bits move by (writes on port 2 - writes on port 1) x one dose | 8 writes on each port of each `both` cell, so no bit moved: c1_0's gap went from -3.467 to -3.416 mV, c1_1's from -9.707 to -9.713 mV |
| the function is expected to change | tests FIRE on all four patterns: the network no longer computes XOR |

**Reading, for this one instance:**
- The adversary who can open every write gate did not rewrite the key. No bit changed, because each port of a `both`
  cell took the same number of writes before it fired alone.
- It did break the function, a change any holder who runs the four tests sees.
- Replaying the training patterns did nothing.

Whether the two ports always take the same number of writes is open. A `both` cell whose two ports differ by one write
would move its bit by one dose, and a bit whose gap is under one dose could then flip. The 17 phase-1 instances would
show whether this happens.
