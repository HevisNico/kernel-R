# Race order: R keeps "same read" against "one before the other", winner included

Development, not preregistered. Plan, prediction, kill criteria and blind verifier committed before any noisy run of
this test: [PLAN_ORDER.md](PLAN_ORDER.md) (commit 93822a08). Results of 4 December 2026.

## Summary

- **The question:** after a race, A and B are both landed in two histories, a natural tie (both silent on the same
  race read) and a late loser (one landed and won, the loop stopped and wrote R on the loser's side, then the owner
  landed the loser after the freeze). Can a blind verifier, using only the reads allowed after the freeze (write gate
  closed, two-level margin read), tell them apart?
- **Verdict by the committed criteria: R keeps the order.** On the 38 runs of the two target histories, the blind
  verifier classed 17 of 17 ties as ties and 21 of 21 late losers as late losers, with the right winner each time.
  No confusion between the two.
- In both histories A and B end landed. What R keeps is the difference between "same read" and "one before the
  other", including the winning side: information that the final reads of A and B alone have lost.
- All runs together: 39 of 40 classed as their history. The one miss (run 339) is outside the two target histories
  and is reported below.
- Without runs 302 and 304 (re-run after a tooling defect, below): 16 of 16 ties and 20 of 20 late losers, every
  threshold still passed. The verdict does not depend on accepting those re-runs.

## Set-up (as in the plan)

One SKY130 deck with three cells (A, B race; R as AND and record) from `research/circuit/cell.spice` through
`research/layered-networks/deck.py`, unchanged; the repository's software router (a FIRE of A or B sends a
0.49-amplitude pulse to R's port 1 or 2 at latch + 0.12 tu); mismatch seed 56047; 27 °C; injected noise; one shared
configuration ([order.json](order.json)), so that noise alone decided whether a run became a tie or a late loser.
Verify reads: write gate sealed for every port, vfire stepped by −0.25 then −0.75 dose. Runs J = 301–340
(`FAKEPID` 560473301–340): 301–320 on worker 1's machine, 321–340 on worker 2's, from the committed files.

The verifier ([verify_blind.py](verify_blind.py)) was run on all 40 VERIFY lines, and its classes were written
([results/CLASS_301_320.txt](results/CLASS_301_320.txt), [results/CLASS_321_340.txt](results/CLASS_321_340.txt))
before the histories were compared.

## Results

| History (from the traces) | Runs | Classed correctly |
|---|---|---|
| Natural tie | 17 | 17 |
| Late loser, A won | 12 | 12 (LATE_A) |
| Late loser, B won | 9 | 9 (LATE_B) |
| **Target histories** | **38** | **38, no tie/late confusion** |
| Incomplete (no landing in 3 race reads) | 2 | 1 |
| **All** | **40** | **39** |

Score: `verify_blind.py score` on [results/VERIFY_ALL.txt](results/VERIFY_ALL.txt) and
[results/TRUTH_STORY_ALL.txt](results/TRUTH_STORY_ALL.txt): accuracy on the target histories 1.0, 0 confusions,
17 ties and 21 late losers (thresholds: at least 10 of each, at least 90 %, fewer than 2 confusions).

Typical reads (latencies in tu after the read; L2 = −0.75 dose):
- tie: A and B fire at both levels; Ra and Rb silent at L2 (a blank port sits on its boundary at L1, so its L1 read
  is a coin toss, as the plan says, and is not used);
- late loser: A and B fire at both levels; the R port on the loser's side fires at L2 (latency 0.87–0.93), the other
  is silent at L2.

### Run 339: the observed limit of the post-freeze read

The trace shows an incomplete race: A and B fired on all three race reads and R fired each time, so nobody landed and
B stayed in the air. The verify reads gave B "fired at level 1, silent at level 2", which the verifier classes as
intermediate, hence OTHER instead of INCOMPLETE. An in-air cell placed a little above its own threshold can thus fall
in the intermediate band. This miss is outside the two target histories and does not enter their denominator. It
locates the limit of the two-level read: "in air" against "intermediate" rests on the level-1 read alone.

### Runs 302 and 304: a tooling defect, the re-runs, and the check without them

- In worker 1's first pass, four runs started together and each compiled the getpid shim (`work/fakepid.so`) at the
  same time. Runs 302 and 304 found a half-written file; the loader printed "cannot be preloaded (file too short):
  ignored", so their noise was seeded by the real process id, not by their `FAKEPID`.
- Worker 1 kept those two outputs unchanged (out_invalid/, on that machine) and re-ran 302 and 304 with the complete
  shim (15,664 bytes). The re-runs are the ones scored above.
- **This departs from the plan**, which provided a re-run only for a simulator abort.
- **Check without them:** removing 302 and 304 entirely leaves 38 runs, 36 in the target histories (16 ties, 20 late
  losers), all classed correctly, 0 confusions: every threshold still passed.
- The defect is in [runbatch.sh](runbatch.sh): the shim must be compiled once before the parallel runs. A fixed
  version is committed separately, after these runs, and was not used for them.

## What this shows, and what it does not

Shown, for one mismatch sample in transistor-level simulation with the injected noise and the repository's ideal
router: after the freeze, with the write gate closed, the allowed reads of A, B and R let a third party tell a natural
tie from a late write of the loser, and name the winner, in every target run.

Not shown:
- **atomicity:** R's write ends about 44 µs after A's decision (worker 1); the protection holds only if the race lines
  A and B are unobservable from outside;
- **the start witness:** a cut before any write (at 1.2 tu) leaves no trace that a race had started;
- a real routing path (here a software router), other dies, temperature, a retention time between freeze and read;
- the comparison with a random number generator plus a fuse: still to be done, on the precise question of who can know
  the winner before R's trace exists.

## Files

- [results/VERIFY_301_320.txt](results/VERIFY_301_320.txt), [results/VERIFY_321_340.txt](results/VERIFY_321_340.txt):
  the VERIFY lines, as sent by the two workers;
- [results/CLASS_301_320.txt](results/CLASS_301_320.txt), [results/CLASS_321_340.txt](results/CLASS_321_340.txt): the
  blind classes;
- [results/TRUTH_STORY_ALL.txt](results/TRUTH_STORY_ALL.txt): the history of each run (the `story` field of its TRUTH
  line). The full TRUTH lines (race reads, owner reads, stored voltages) were sent by the workers and are summarised
  here; the exact files stay on the workers' machines (out/TRUTH.txt).
