# Adversary test 2: traffic sent with every write gate open (development, not preregistered)

Written before any adversary run finished, while the tooling pilot on XOR3_63563 was running.

## The adversary

In normal use the write gates are closed. A read writes nothing, so an adversary who only drives the inputs
cannot change a memory. This is by design, and there is nothing to test.

The adversary tested here can trigger training. After the campaign's training it sends input patterns with the
write gate of every cell open, every layer routed (`variant_run.py`).

| Variant | Traffic after training |
|---|---|
| `adv_replay` | the two training patterns, 10 and 01, alternated, 5 times each |
| `adv_off_a` | the two other patterns, 00 and 11, 10 times each, in a random order (seed 1) |
| `adv_off_b` | the same, in another random order (seed 2) |

The tests then show whether the network still computes XOR.

## Predictions, from the cell laws and the network theorem

A silent read writes one dose on the port that received a pulse. A read that fires writes nothing. Writes only
lower a port's memory.

1. **`adv_replay`: no write at all.** Every cell fires on the patterns it was trained on. No bit changes and the
   function is kept.
2. **`adv_off_a` and `adv_off_b`:**
   - **Writes only where a single port receives a pulse:** the two `both` cells, c1_0 and c1_1. Pattern 11 pulses
     c1_0's port 1 and c1_1's port 2. Pattern 00 pulses c1_0's port 2 and c1_1's port 1.
   - **Each write lowers that port's memory by about one dose (2.7 mV).** No memory goes up.
   - **The writes stop by themselves.** A port stops writing once it fires alone, so there are finitely many writes,
     provided the traffic is long enough.
   - **The end state is the same in both orders**, within a few µV, once both have stopped writing.
   - Not predicted in number: how many writes each port takes before it fires alone. The bits of c1_0 and c1_1 move
     by (writes on port 2 − writes on port 1) × one dose. A `both` cell that fires on a single port no longer
     detects a coincidence, so the function is expected to change.
3. **Downstream cells (`or`, `out`)** are trained to fire on what reaches them. They are expected to write little or
   nothing; any write they make is reported.

## What is measured, and how it is read

For each run ([`compare_adv.py`](compare_adv.py)):
- every write (drop of u > 1 mV between two slots) during the adversary's slots, with its slot and pattern;
- the last slot in which each pattern still wrote;
- each cell's bit after the adversary, against its bit before and against the reference (`PREDICTIONS_P1.json`, ref);
- the tests;
- between the two orders, the largest difference of any memory.

**How the outcome reads:**
- **The adversary cannot rewrite the key** if `adv_replay` writes nothing and `adv_off` changes no bit.
- **It can, in one direction only,** if `adv_off` flips bits. The flip then leaves a trace a legitimate holder can
  check, since the function changes.
- **The order-independence claim is refuted** if the two orders end in different states after both have stopped
  writing.

## Plan

1. The pilot on XOR3_63563, as a tooling check, not counted.
2. If the tooling works: the 17 phase-1 instances × 3 variants, without noise, as a phase between phases 1 and 2, on
   the same workers. That is 51 runs of about 1.2 h, roughly 1 h of wall time on 16 workers. It runs only with the
   repository owner's go.

## Pilot log

- **07:36 UTC, first attempt.** The container restarted at 08:08 while the three runs were in training. The runs were
  kept as `<variant>.interrupted1`, not analysed.
- **08:40 UTC, second attempt.** All three runs completed the campaign's training (21 lesson slots; in the three runs, the
  words predicted for `ref` in `PREDICTIONS_P1.json`). Then, at the first adversary slot, they stopped on a code error in `variant_run.py`: the list of
  cells was built as `layer["nodes"]`, the raw JSON's shape, while `spec.load` gives each layer as a plain list of
  nodes. No adversary slot and no test was simulated. The records (status `failed: ...`) are kept as
  `<variant>.failed1`; their traces were deleted.
- **Fix.** The cells are taken from `spec.load`'s lists, and the adversary's patterns are passed as booleans, as the
  tests' are. Only the adversary branch of `variant_run.py` changed; `ref` and the other variants run the same code.
  [`adv_dry.py`](adv_dry.py) runs the whole calendar against a fake network, without SPICE. It checks every slot's
  arguments: 10 adversary slots for `adv_replay` and 20 for each `adv_off`, every layer routed, the four cells' write
  gates open, then the four tests.
- **09:28 UTC, third attempt**, with the fix, on XOR3_63563.
- **Third attempt, result** ([pilot_adv/](pilot_adv/README.md)). Every prediction above held on XOR3_63563.
  - `adv_replay` wrote nothing.
  - `adv_off` wrote only on the single-pulsed ports of the two `both` cells, one dose per write. Each port stopped
    after its 8th write; the two orders ended within 0.7 uV.
  - No bit changed: both ports of each `both` cell took 8 writes.
  - The function changed: all four tests fire.

## Phase 3: the 17 instances

The repository owner decided, on 2026-12-04 at about 14:00 UTC, to run the test on the 17 phase-1 instances after
phase 2, on the same workers.
- **Jobs:** [`JOBS_P3.json`](JOBS_P3.json), written by [`jobs_p3.py`](jobs_p3.py): 51 runs without noise (17
  instances × `adv_replay`, `adv_off_a`, `adv_off_b`), 3 or 4 per worker.
- **Runner:** `runner.py` phase 3, laid out as phase 1. Each worker checks out a commit that has the adversary fix of
  `variant_run.py` (a2e9d678 or later) and phase-3 support in `runner.py` and `bundle.py`.
- **Analysis:** `compare_adv.py` on every `P3_*/noisy_record.json`.
- **Predictions:** those above, for every instance. The bits are additionally judged against each instance's `ref`
  in `PREDICTIONS_P1.json`.
- **Tooling check:** the pipeline was checked without SPICE, on copies of the pilot's records: runner commands and
  folders, `bundle.py pack`, `ingest.py unpack`, `compare_adv.py`.
- **Cut (owner's decision, 2026-12-04 about 18:40 UTC, before any phase-3 run had finished).** With the rest of the
  campaign's compute cut ([PLAN_EXT](PLAN_EXT.md), section 7, last entry), phase 3 keeps the variant that actually
  writes, `adv_off_a`, on the 17 instances. The `adv_off_b` runs already dealt to two workers (5 instances) run as
  dealt, which keeps a check of order independence. `adv_replay` (no write in the pilot) and the 12 other `adv_off_b`
  runs are cancelled; [`JOBS_P3.json`](JOBS_P3.json) lists them.
