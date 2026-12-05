# Test 1: automatic calibration on seed 56047 (the exploration's circuit)

**Purpose.** Check that `calib_order.py` (stage D, no hand step) finds again the values that the exploration
measured by hand on the same circuit (PR 211, `order/PLAN_ORDER.md`).

**Files.**
- `CALIB_wide_intervals.json`: first version of the script (wide search intervals), 2082 s.
- `CALIB.json`, `race.json`: the same circuit with the final stage D code. `race.json` is also the frozen
  configuration of the reference noisy run (`reference/ref56047_race.json`, byte-identical copy).

**Result.**

| | by hand (exploration) | automatic |
|---|---|---|
| A boundary (V) | 0.384293 | 0.3843006 |
| B boundary (V) | 0.384793 | 0.3847963 |
| dvf1 / dvf2 (V) | −0.00487 / −0.0146 | −0.004837 / −0.014510 |
| realised shifts A, B (dose) | 0.253 / 0.749, 0.255 / 0.756 | 0.253 / 0.747, 0.254 / 0.754 |
| end-to-end checks | | TIE, WIN_A, LATE_A |

Boundaries agree within 5 µV (the search resolution). R's read amplitudes differ (0.988 / 0.946 against 1.0008 /
0.9592) because the script places R 1.25 dose below its coincidence boundary instead of the hand value 0.383 V.
Narrow search intervals give the same values within the resolution (1516 s instead of 2082 s).
