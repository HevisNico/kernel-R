# 08. R's coincidence window and the race-boundary rounds (final code)

Stage D with the code to be frozen (step 1b in rounds, step 3b R's window).

| file | circuit | where | result |
|---|---|---|---|
| `CALIB_53315.json`, `race_53315.json` | 53315 | local | eligible, 2642 s; 1 round; window [-0.3, 0.3] tu |
| `CALIB_53315_second.json` | 53315 | local, run again | equal to the first except `seconds` (2673 s); race.json byte-identical |
| `CALIB_74326.json` | 74326 | dev session | eligible, 2353 s; 1 round (B moved 0.8 uV); window [-0.3, 0.3] tu |
| (not kept: transfer corrupted) | 76805 | dev session | not eligible: "b_pair5: transition zone of width 48 uV" in round 2 |

Every window read is one of the two allowed outcomes: R fires and no port writes (< 0.0002 dose), or R stays
silent and each port writes one dose (0.999 to 1.003). 53315's race boundaries are identical to its earlier
one-round calibration (round 1 is the previous procedure). See `DEV_NOTES.md`, "R's coincidence window" and the
sections after it.
