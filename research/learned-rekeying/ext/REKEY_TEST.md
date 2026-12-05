# Re-keying test: train only port 1, or only port 2, of the `or` cell (development, not preregistered)

## In short

- **The idea.** The key is changed by choosing how the circuit is trained. Here the choice is one public bit s, which
  picks which half of the `or` cell (c2_0) is trained:
  - s = 0: only port 1 (variant `mask_or_g1`, already run in phase 1);
  - s = 1: only port 2 (variant `mask_or_g0`, new).
- **The question.** Does the cell's bit change with s, as predicted, in real network runs (not only in the cell-level
  model)?
- **The cost.** 17 runs without noise, at 27 °C, tt, one per instance, run with phase 3 on the workers.
- **The decision.** The owner agreed on 2026-12-04 at about 15:45 UTC ("Yes pr la variante").

**Not run.** On 2026-12-04 at about 18:40 UTC the owner cut this campaign's compute to what the new-key direction
needs. Re-keying by a public training choice adds no entropy, so this test was dropped before any run. The predictions
below stay as committed.

## What is predicted, before any run

[`PREDICTIONS_P4.json`](PREDICTIONS_P4.json) (sha256 in [`PREDICTIONS_P4.sha256`](PREDICTIONS_P4.sha256), written at
[`PREDICTIONS_P4.written_at`](PREDICTIONS_P4.written_at)) is `predict.py` on the 17 instances, with the new variant
added. Every earlier variant's predictions are unchanged, bit for bit, from `PREDICTIONS_P1.json`.

- **Per run:** every word and every final sign of the 4 cells, as in phase 1.
- **c2_0's bit:** it differs between s = 0 and s = 1 on 10 of the 17 instances.
- **Known weakness, visible in the predictions:** with s = 1 the bit is mostly + (14 of 17), with s = 0 mostly
  − (12 of 17). So an attacker who knows s can guess much of the bit. This test checks the mechanism; it does not fix
  the weakness.

## The assumption this test puts at risk

The model predicts the words of the trained groups with the calibration words. With `mask_or_g1` the dropped group
came after the kept one, and phase 1 held on all 17 instances. With `mask_or_g0` the dropped group is the first one.
Two things could go wrong:
1. c2_0's group-1 word changes when group 0 was not trained before it;
2. c3_0's training changes, because c2_0's outputs change. Phase 2 saw such a knock-on effect once, at 85 °C.

Either would show as a refuted word and would be reported as such.

## How it is judged

[`compare_p4.py`](compare_p4.py) checks each run, like a phase-1 run without noise:
- the first-slot memories equal campaign v6's N0 bit for bit;
- every word and every final sign is judged (held / refuted).

It then measures, from the runs themselves, how often c2_0's bit differs between s = 0 (the phase-1 `mask_or_g1` run)
and s = 1.
