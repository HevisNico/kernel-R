# XOR step 1: the port-order confound. Plan written BEFORE the grid

Dated 2026-11-28. No grid run has been made when this file is committed. This step is exploratory. It builds a
construction only: it validates nothing and changes no verdict. Under the preregistration, `ssFF` against `sssFF` stays
a full refutation.

## The question

In the replay of 9618a665 (REPLAY_REPORT.md), each refuted cell and its witness received opposite port orders at
1.6 µs separation:
- 27735: refuted c1_0 got 11.2/12.8, witness c1_1 got 12.8/11.2;
- 88529: refuted c1_1 got 12.8/11.2, witness c1_0 got 11.2/12.8.

That replay cannot tell whether the `s` belongs to the cell or to the order. This grid gives each of the four cells both
orders, at the same separations.

## Chain, checked before this plan

- ngspice 42+ds-3build1, the PDK sky130_fd_pr at 1232782c, Python 3.13.18, and numpy 2.3.5. Lean 4.35.0 was also
  installed. `envcheck_layered4.py check` passes.
- The stage-D code is a clean local clone of the freeze at 5d02acce.
- The instance folders are `out_K01/XOR3_88529/D` (evidence/combined-rehearsal-K01) and `out_K03/XOR3_27735/D`
  (evidence/combined-rehearsal-K03), each fetched by name and file by file.
- The check: replay.py's cases 1 and 3 on XOR3_88529 were rerun. The symbols, latch (Δ 0.000 µs), u (Δ 0.0 µV) and
  common max (Δ 0.000 mV) match REPLAY_TABLE.json. The replay.raw data blocks are byte-identical to the published raws,
  which match RAW_SHA256SUMS.txt. My raws differ from them only in the ngspice Date header line.

## The grid

The driver is grid_replay.py: replay.py of 9618a665 with one change. The slot-2 dates of the two studied cells of the
instance come from the command line. Everything else is replay.py's:
- the published deck (asserted identical);
- the preset and lesson slots 0 and 1 exactly as stage D ran them;
- the other cells at 2.4/2.4 µs;
- the whole 240 µs watch window;
- the same saved vectors;
- the noise-grid assert.

- **Mean arrival.** Fixed at 12.0 µs from slot 2's T.
- **Separations.** Only 0, 0.8 and 1.6 µs. The noise grid is 400 ns with a 100 ns offset (`noise_step_s` 4e-7,
  `snap_offset_s` 1e-7), and T is on it. So a date T + x is on the grid only if x is a multiple of 0.4 µs. At mean 12.0,
  12.0 ± s/2 is then legal only for s a multiple of 0.8 µs. 0.4 and 1.2 µs are not legal at this mean, and they are not
  run. Changing the mean to reach them would break the fixed-mean condition.
- **Orders.**
  - p1first: port 1 at 12.0 − s/2 and port 2 at 12.0 + s/2.
  - p2first: the reverse.
  - At s = 0 the two orders coincide, so it is run once.
- **The cells.** In one run, both studied cells of the instance get the same order and separation:
  - 27735: c1_0 (refuted) and c1_1 (witness);
  - 88529: c1_1 (refuted) and c1_0 (witness).
- **Runs.** There are 2 instances × (1 + 2 + 2) = 10 runs:

| Run | Dates (port 1 / port 2, µs from T) | c1_0 sees | c1_1 sees |
|---|---|---|---|
| p1first_0.0 | 12.0 / 12.0 | (simultaneous) | (simultaneous) |
| p1first_0.8 | 11.6 / 12.4 | its network order | the swapped order |
| p2first_0.8 | 12.4 / 11.6 | the swapped order | its network order |
| p1first_1.6 | 11.2 / 12.8 | its network order | the swapped order |
| p2first_1.6 | 12.8 / 11.2 | the swapped order | its network order |

In the rehearsal network, c1_0 got port 1 first and c1_1 got port 2 first, in both instances.

- **Built-in consistency checks.** They are not new results:
  - p1first_0.0 must reproduce the published case 2 (same dates) for both cells of each instance.
  - At 1.6 µs, each cell in its own network order has the same dates as in the published case 3. Only the other studied
    cell's dates differ (they are now swapped). If the symbol of a cell in its network order at 1.6 µs differs from the
    published case 3, the other cell's dates act on it through the shared deck. That would be reported first, and the
    order reading below would be suspended for that instance.
- **Timing.** One run takes about 8 minutes on one core (measured in the check). The 10 runs go 4 at a time on 4 cores:
  about 25 to 40 minutes.

## Recorded per run and per studied cell

All of these are over slot 2's window [T, T+240 µs] (grid_analyze.py):
- the symbol (F or s), and the latch time from T;
- u per port before the read (the `u` stage D measures), and u1 − u2;
- each port margin vs − vrefsn: its maximum and the time of that maximum;
- the common margin m = vrefmn − vq:
  - its maximum and the time of that maximum;
  - its first upward crossing of 0 after T;
  - its value at T and just before the first arrival.
  The comp subcircuit defines no offset, so 0 is the only threshold used. No other threshold is invented.

## Pre-network quantities per cell

These are recorded from the instance's evidence root, unchanged. They are measured on the isolated cell before any
network run.
- From D/fit_d.json:
  - anchors d, g1, g2, H;
  - D_mV per port;
  - sensitivity per port;
  - drift_V per port;
  - settled_writes;
  - the K0 and K3 min_slack entries (the stop margin, early silence k=0 and k=1, the silent masks, anchor (1,2)), with
    trainError and testError.
- From D/record.json (stage D's own runs):
  - for each lesson slot 0 to 2, the latch time from T at 2.4/2.4 µs;
  - u before each slot, and u1 − u2;
  - the lesson word.
- Already known before this plan, from the K0 note and the replay report:
  - the K0 stop margins (376 and 5 600 for 27735; 9 368 and 893 for 88529);
  - the stage-D slot-2 latch times;
  - u before the third read.
  They are not hidden from the reader. They are listed here so that what was known is explicit.

Some quantities are measured on the isolated deck but need the network arrival dates: the replay's common margin at
s = 0, for example. They are kept in a separate class, (b). Class (a) holds the stage-D and fit_d quantities, which a
pre-network check can have today.

## Reading, fixed now

1. **Per cell, per order.** The symbols at s = 0, 0.8 and 1.6 are listed as observed.
2. **Does order matter?** A cell's result depends on order at a separation if, at that separation, its symbol differs
   between p1first and p2first.
   - "Order matters for this cell" is stated only from symbol differences.
   - If the symbols agree, the differences in common margin are reported descriptively and get no causal reading.
   - Each cell is read on its own, and the instances are not pooled (the 2026-11-27 addendum).
3. **The four possible patterns** at 1.6 µs, per instance:
   - **The refuted cell gives s in both orders, and the witness F in both.** The `s` goes with the cell at the tested
     points, not with the order.
   - **Each cell gives s in one order only.**
     - If that order is the same for both cells of an instance, the `s` goes with the order (for that instance, at the
       tested points).
     - If the orders differ, the pattern is reported as observed.
   - **The witness gives s in the swapped order, and the refuted cell s only in its network order.** Order matters for
     both cells. The two cells need not be the same.
   - **Any other pattern** is reported as observed, with no causal reading.
4. **Candidate separators.** These are classes (a) and (b) above, plus the per-run u1 − u2 signed by which port arrives
   first. The units are (cell, order, separation) points.
   - A quantity "separates F from s at the tested points" if a single threshold puts every s point on one side and every
     F point on the other.
     - A per-cell quantity (class a) can only do this if each cell's outcome does not depend on order. Otherwise it is
       reported as not separating alone.
     - Every quantity that separates is listed, not just the best one.
   - With four cells and at most a few s points, many quantities will separate by chance. The rule is written as
     EMPIRICAL, valid at the tested points only, and the count of s and F points is stated beside it.
   - **Abstention.** The interval between the closest F value and the closest s value of a separating quantity is a
     zone of abstention. No call is made inside it.
     - Values beyond the tested extremes are outside the data too. Any use of the rule there is flagged as an
       extrapolation.
     - Between the tested separations (0, 0.8, 1.6 µs), nothing is claimed. Without a bound on how the margin varies
       between them, results are "stable at the tested points" only.
5. **What this step cannot establish.**
   - It explains, at most, which quantities co-vary with the `s` on these four cells.
   - It is no predictive rule. Such a rule would have to be frozen and then tested on new development seeds.
   - No verdict changes.

## Outputs

These are kept outside the git tree:
- the raws (about 15 MB each, not committed);
- their sha256, listed in RAW_SHA256SUMS.txt.

These are copied into this folder:
- PLAN_STEP1.md (this file);
- grid_replay.py and grid_analyze.py;
- GRID_TABLE.json and CELL_PARAMS.json;
- the per-run replay.json files;
- RAW_SHA256SUMS.txt;
- STEP1_REPORT.md, which holds the table and the reading.
