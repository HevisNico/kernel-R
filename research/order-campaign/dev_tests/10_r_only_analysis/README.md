# 10. What the second rehearsal says about R itself (development analysis, after the fact)

After the second rehearsal stopped (`09_second_rehearsal`), an independent audit pointed out that the only failure
was a readout of B, not of R: in the frozen verifier, R's ports alone decide the order (tie, A first, B first), and
the A/B reads only tell whether the race finished and the holder landed the loser. This folder looks at R directly,
on the rehearsal's data. **It is an analysis made after seeing the results, not a preregistered test**; it informs
the decision below and is not evidence for the claim.

## 1. The order read from R's ports alone

Rule: neither of R's ports fires at level 2 -> no order (tie); only port b fires -> A first; only port a -> B first.
Applied to every completed run of the rehearsal and compared with the reference trace:

- counted owner runs: 103 of 103 correct (48 ties, 55 late losers), including `o75849_4`, read as a tie;
- control runs: 12 of 12 correct (and 1 out of count, also correct);
- the 2 incomplete runs read "no order", as expected (R is blank when the race does not finish).

## 2. R's read margins at level 2 (noiseless)

For each of the 13 eligible circuits and each port of R, the sealed read boundary at R's read amplitude and dvf2
(bisection to 2 uV), expressed in R's own dose: the margin of a blank port (it must stay silent) and of a port holding
one written dose (it must fire). Data: `r_level2_margins.jsonl`.

| circuit | R dose (mV) | port 1 blank / written | port 2 blank / written |
|---|---|---|---|
| 42386 | 1.351 | 0.492 / 0.508 | 0.494 / 0.506 |
| 47484 | 1.339 | 0.503 / 0.497 | 0.501 / 0.499 |
| 51257 | 1.351 | 0.496 / 0.504 | 0.497 / 0.503 |
| 72183 | 1.352 | 0.492 / 0.508 | 0.508 / 0.492 |
| 75849 | 1.344 | 0.494 / 0.506 | 0.491 / 0.509 |
| 77401 | 1.347 | 0.515 / 0.485 | 0.511 / 0.489 |
| 83248 | 1.344 | 0.498 / 0.502 | 0.498 / 0.502 |
| 87297 | 1.340 | 0.504 / 0.496 | 0.505 / 0.495 |
| 88322 | 1.345 | 0.503 / 0.497 | 0.500 / 0.500 |
| 90311 | 1.339 | 0.499 / 0.501 | 0.506 / 0.494 |
| 92135 | 1.341 | 0.510 / 0.490 | 0.506 / 0.494 |
| 94831 | 1.347 | 0.487 / 0.513 | 0.484 / 0.516 |
| 95556 | 1.355 | 0.503 / 0.497 | 0.499 / 0.501 |

All 52 margins between 0.484 and 0.516 dose.

These margins are about 0.5 dose on both sides, against a read noise of about 0.08 dose (measured in development:
1 miss in 40 noisy reads at 0.15 dose of margin, on each side of an R port). A/B's level-2 margin for a landed cell
was only 0.20-0.26 dose, which is why the one failure came from A/B and not from R.

## 3. R's mark through the owner phase, and A and B's doses

From the reference traces of the 117 completed runs:
- R's stored mark changed by at most 0.0012 dose over the owner phase (R's gate is closed), and by at most 0.0008
  dose during the verify reads;
- the doses written by A and B are the same whatever the story: ties 1.000 +- 0.006 (n = 104), race winners
  1.000 +- 0.007 (n = 55), late losers 0.999 +- 0.007 (n = 55). After the holder's work, A and B cannot be told apart
  by their state, as the claim assumes.

## Reading

R kept the order in every run, with large read margins and a stable mark. The audit also noted that, in this design,
this is largely structural: R's write gate is closed during the owner phase and the holder can reach neither R nor
the winner, so R's ways to fail are a wrong or partial write during the race, a lost mark, or an unreadable mark;
none was seen. A confirmatory campaign with the order read from R alone (and the A/B readout as a separate verdict,
with repeated reads) was designed, but not run: about 100 machine-hours would confirm a modest, mostly structural
property whose outcome these data already make very likely. The owner decided to stop here and document.
