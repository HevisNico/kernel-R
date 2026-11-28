# Step 2: why three seeds are inadmissible (eligible_K0 false)

Read from each seed's D/fit_d.json (the per-cell verdicts) and D/prediction.json, on the helper branches as verified
(VERIFY_HELPERS.md). A seed is eligible_K0 only if every cell is valid at K0. Only the cells that fail are listed.

| Seed | Cell (gate) | K0 | K3 | Failing clause(s) |
|---|---|---|---|---|
| 67303 | c1_1 (both) | invalid | invalid | g0 stop margin and anchor (1, 2): slack −9 at K0, −2517 at K3 |
| 67303 | c3_0 (copy) | valid | invalid | g0 stop margin and anchor (1,): slack −696 at K3 |
| 95656 | c3_0 (copy) | invalid | invalid | g0 stop margin and anchor (1,): slack −58 at K0, −1308 at K3 |
| 96067 | c2_0 (either) | invalid | invalid | g0 early silence k=2: slack −426 at K0, −4718 at K3 |
| 96067 | c1_0 (both) | valid | invalid | g0 early silence k=2: slack −936 at K3 |

- **What this confirms.** It confirms H2's report for 67303 (c1_1 at K0 and K3; c3_0 at K3) and for 95656 (c3_0 at K0
  and K3).
- **What it adds.** For 96067, the K0 failure is c2_0, the `either` cell, not a two-port cell. 96067 c1_0 fails only
  at K3.
- **What it does not cover.** 76876 c1_1 is valid in fit_d.json at K0 and K3. Its slot-2 read is not F, and that is
  what excludes it.

**Kept apart from the "near threshold" cells.** 76876 c1_1 and 96067 c1_0 are both s at all 9 step-2 readings, with no
latch even at simultaneous inputs. They are not near-threshold cells, and they are not counted with them. By contrast,
67303 c1_1 (m_cal 119 ns) fires at simultaneous inputs and is silent at every non-zero separation.
