# Test 2: automatic calibration on two code-check seeds (61001, 61003)

**Purpose.** Run stage D on circuits other than the exploration's, outside any draw, before freezing anything.
These two seeds are in the campaign's exclusion list.

**Result** (final transition-zone rule, `../../DEV_NOTES.md`):

| | 61001 | 61003 |
|---|---|---|
| open boundaries A / B (V) | 0.385720 / 0.386177 | 0.385361 / 0.384694 |
| dvf1 / dvf2 (V) | −0.00468 / −0.01405 | −0.00478 / −0.01435 |
| realised shifts A (dose) | 0.254 / 0.753 | 0.257 / 0.762 |
| realised shifts B (dose) | 0.253 / 0.749 | 0.249 / 0.735 |
| R coincidence boundary (V) | 0.386723 | 0.384505 |
| fallback to the wide interval | 1 (R) | 0 |
| transition zones | 1 (R, 4.1 µV) | 0 |
| end-to-end checks | TIE, WIN_A, LATE_A | TIE, WIN_A, LATE_A |

Both eligible. 61001 first failed under the earlier rule (any non-monotonic response made the instance ineligible):
see test 3. These calibrations predate the frozen probe counts and the sorted log, so their `CALIB.json` is not the
final format; their `race.json` is unaffected (test 6).
