# XOR step 1, addendum: the secondary points at 0.4 and 1.2 µs (mean ≠ 12.0)

Dated 2026-11-28. This addendum is committed before any secondary run. Like the plan, it is committed locally only, with
no prior public timestamp.

## The two moments, stated plainly

- **When the points were requested.** The coordinator asked for them at 14:18 UTC, before the main grid's results
  existed. The main grid was launched at 14:19 and its 10 runs ended at 15:03.
- **When this reading plan was written.** Only after the main grid's results had been seen, and seen IN FULL. The
  coordinator's messages reached this worker at 15:07. By then the worker had already read the main grid, written
  STEP1_REPORT.md, and committed it locally (eea104de).
- **What was known when this addendum was written.** In the main grid (mean 12.0 µs):
  - both refuted cells give F at 0 and 0.8 µs and `s` at 1.6 µs, in both orders;
  - both witness cells give F at every point.
  The reading rules below were therefore written knowing those results.

## The runs

The driver is grid_replay2.py: replay.py of 9618a665, with the slot-2 dates of the two studied cells taken from the
command line, a free mean, and the order chosen per cell. Everything else is unchanged.

All dates are µs from slot 2's T and lie on the noise grid (asserted). The step is 0.4 µs from T, so ±s/2 = ±0.2 or ±0.6
needs a mean of 11.8 or 12.2. Both nearest legal means are run.

| Mean | Sep | Early / late date |
|---|---|---|
| 11.8 | 0.4 | 11.6 / 12.0 |
| 12.2 | 0.4 | 12.0 / 12.4 |
| 11.8 | 1.2 | 11.2 / 12.4 |
| 12.2 | 1.2 | 11.6 / 12.8 |

For each (mean, separation) and each instance, there are two runs:
- **Run "net".** c1_0 gets p1first and c1_1 gets p2first. Each cell is in its rehearsal-network order.
- **Run "swap".** c1_0 gets p2first and c1_1 gets p1first. Each cell is in the swapped order.

This makes 2 instances × 4 (mean, separation) × 2 = 16 runs. Each cell receives each order once at each point. The dates
each cell actually received are recorded per cell (replay.json `times_us`, and `arrivals_from_T_us` in the table).

- **Estimate.** About 8 to 8.5 minutes per run, 4 at a time on 4 cores, so 4 waves and roughly 35 minutes. This is well
  below 3 hours, so no point is dropped.

## Reading, fixed now (after the main grid was seen)

- **Label.** Every secondary point is labelled "mean ≠ 12.0, never pooled with the main grid". It goes in its own table.
  No rule, count or interval of the main reading uses it.
- **What is recorded.** The same quantities as in the main grid (grid_analyze.py).
- **Per cell, per mean, per order.** The symbol at 0.4 and 1.2 µs is listed as observed.
- **Order.** If the two orders give different symbols at the same (mean, separation), that is stated. Port order would
  then have to enter any future rule.
- **Brackets.** If a cell gives F at one tested separation and `s` at the next, at the same mean and order, this is
  written as "two measured points that bracket an observed change". No single threshold is claimed over the interval.
  - A 1.2 µs point at mean 11.8 or 12.2 does not bracket anything with the main grid's 0.8 or 1.6 µs points, because
    the means differ. Any such comparison is written as indicative only.
- **Mean.** If the two means give different symbols at the same separation and order, that is stated as an effect of
  the mean at that point, with no interpolation.
- **Witnesses.** A witness giving `s` anywhere is reported as observed, with no causal reading.
- **Scope.** As in the plan: stable at the tested points only, no claim over a continuous range, and no verdict
  changes.
