# Temperature study: plan (revision 5)

**Status: development, not a preregistered campaign.** Simulation only (SKY130, ngspice). This file is pushed alone,
before any counted run, on the branch that already holds the frozen tooling, as margin-trim step 2 did. Nothing here is a claim about
silicon.

## 1. Question

All kernel-R campaigns so far ran at 27 °C. Two questions:

- **A. Does the theory predict at another temperature?** Per-cell measures, prediction and training all at the same
  temperature T.
- **B/C. Does a network trained at 27 °C keep computing when the temperature changes afterwards?** B: read-only. C: the
  v6 lesson calendar continues with writes enabled, so a cell that has fallen silent takes doses (C can repair only in
  that direction: writes only add; a cell made too excitable cannot be corrected).

## 2. Instances (fixed, no choice)

All 54 v6 instances held at K3: 41 NOT1, 7 ANDOR3, 6 XOR3 (`RESULTS.json`, `groups`, on `evidence/campaign-v6-analysis`).
NOT1_47121 was used to develop the tooling; it stays in the list and is flagged in every table. No new seeds are drawn;
the v7 exclusion list already contains every v6 seed, and this file asks v7 to keep them there.

## 3. Conditions

- **Temperature grid**, fixed by rule and not by what converged in the pilot: −40, −20, 0, 60, 70, 85 and 125 °C.
- **Arm A**: T = 0, 60 and 85 °C for every instance; NOT1 at every grid temperature. 85 °C is included so that arm A can
  be compared with arm C at a temperature where C repairs.
- **Arms B and C**: every grid temperature, for every instance.
- **Transfer** (B and C), from the end of the 27 °C N0 training, by the cell's preset plus one read-only probe at T and
  one correction step (a direct initial condition on the memory node is overridden by the amplifier that drives it;
  shown in the pilot). Two variants, both run:
  - **(i) primary, charge-conserving**: the total charge of the floating `sum` node is kept,
    Q = cf·(v(sum) − v(vmem)) + q_gate + q_switch, so u_T = u_end + (q_par,T − q_par,27)/cf;
  - **(ii) secondary, u fixed**.
  Their difference (in u, in margin, in outputs) is reported for every run.
- **Noise**: none. Every counted run is noiseless, so each outcome is deterministic; noise is a later question.
- **Leak**: no imposed leak, as in v6 (gl = 0, rlk = 1e18). The device models' own leakage on the floating node is
  present and is measured: on the pilot instance u drifts +7.8 µV per slot at 85 °C and +193 µV per slot at 125 °C,
  that is, with the v6 slot spacing of 440 µs, about 18 mV/s and about 440 mV/s. One dose in this
  design is about 2.71 mV (measured on the pilot instance: 2.710 to 2.712 mV at 0, 27 and 60 °C; the family design point
  doubled the 1.35 mV dose of the single-cell circuit), so a dose is lost in about 150 ms at 85 °C and about 6 ms at
  125 °C. Hot outcomes therefore depend on duration, and the time base below is part of the plan.
- **Time base** (values fixed in the tooling at the plan commit, stated here): for B, the delay between the end of the
  transfer and the first read, the number of passes and the total duration; B is read at its first and its last pass, so
  a failure can be attributed to the shift at transfer or to the leak during the run; for C, the duration of the
  calendar and the delay between its last lesson and its test reads. Values as the tooling runs them (simulated
  time): the preset ends at 2.1 µs; the first slot is at 160.1 µs; slots every 440 µs; each read is watched until
  240 µs after its slot. B: the transfer is the final run's own preset, the first read slot comes 158 µs after it; one
  pass presents each input pattern once (NOT1: 2 slots, 0.84 ms); B runs 3 passes (NOT1: 2.6 ms; `arms_bc.sh` takes 3 as its sixth argument, PASSES, whose default is 1) and is reported at
  the first and the last pass. C: the v6 lesson calendar from the first slot, test reads one slot (440 µs) after the
  last lesson. A: as v6 (NOT1 pilot: stage D 15.5 / 19.9 / 16.8 ms simulated at 27 / 0 / 60 °C).
- **What the leak means at these durations** (pilot instance, measured u drift, gl = 0): ≤ 0.2 mV/s up to 60 °C,
  4.5 mV/s at 70 °C, 17.7 mV/s at 85 °C, 64 mV/s at 100 °C, 440 mV/s at 125 °C; it is the switch transistor's
  source-bulk junction current (13.2 pA at 125 °C over 30 pF). Over a B run of a few ms the drift is negligible below
  100 °C (85 °C, 2.6 ms: about 0.05 mV) but about 0.4 dose at 125 °C (about 1.1 mV). So below 100 °C a B failure comes
  from the transfer itself; at 125 °C the leak during the run also counts, which the first/last pass separates.
- **Arm A, sealed before running**: for each worker, the predictions made at T (stage D at T) are committed and pushed
  before any network run at T, and the runs refer to that commit (the two-commit pattern of margin-trim step 2).

## 4. Outcomes and denominators

For each arm, temperature and (for B/C) variant, each instance is **completed** or **not completed** (simulator failure,
missing run). Not-completed runs are listed with their log line and are never rerun with changed options or stop
points. A failure of variant (i) does not remove variant (ii) at that temperature, and no temperature is dropped. A run
the frozen v6 code declares failed (its FATAL list includes ngspice's "singular matrix" warning, printed at the
operating point during dynamic gmin stepping even when true gmin stepping then converges) is counted not completed
like any other; the pilot met this once, at −20 °C for one exact preset value (B_i and C_i of NOT1_47121), and the
v6 code is not changed.

| Arm | Counted outcome | Denominator |
|---|---|---|
| A | the run at T agrees with the prediction made at T (every letter, cell bit and output) | instances eligible at T (kernel gate and, for XOR3, the timing rule, both at T), completed |
| A | eligibility at K0 and room at K3, at T (what a prediction under noise would have been) | all 54 |
| B | **holds**: every output right and no read changes sign, at the first pass and at the last pass, for the stated duration | completed |
| B | first grid temperature at which the instance fails, on each side of 27 °C, at the first pass and at the last pass | all 54 |
| C | **follows**: every output right at the end of the calendar, all writes on reads that should fire and fell silent | completed |
| C | **does not follow**: a wrong output at the end, or any read that fires where it should stay silent (too excitable) | completed |

Also reported per run: the minimum v6 timing margin, the u drift per second, the number and slots of C's writes and
its write rate (writes per second of calendar; under a continuous leak "follows" is a steady state, not a one-off
repair), and the direction (too weak / too excitable) of every read that changes. Arm C at 85 °C is compared with arm A
at 85 °C, as a description with no pass or fail: the outputs and cell bits, the stored u of each port (the difference
in doses) and the minimum timing margin.

No verdict threshold is set: this is a measurement, reported in full. Every table cell gives its number of
not-completed runs beside it, so a mostly not-completed cell reads as uninformative, not as a pass. The text will say "in simulation, noiseless,
ideal references".

## 5. Controls (all must pass before any counted run)

1. 27 °C reproduction byte for byte against the published seal, with the one declared substitution (the inverter-gate
   JSON embeds an absolute path; the published one is used).
2. The mismatch draw unchanged across temperatures (device parameters printed in each deck).
3. Each deck carries exactly one `.option temp=` line with the requested value.
4. The 27 °C transfer reproduces the trained network's reads exactly (pilot: residual ≤ 0.2 µV).
5. The node charge of variant (i): ngspice's BSIM4 qs excludes the source-bulk junction of the switch transistor; its
   change from 27 to 125 °C is about 6.4 aC, 8·10⁻⁵ of one dose (0.2 µV of u), so it is left out (pilot instance).
6. The preset-equation offset correction is documented with its before/after (without it, 0.17–0.30 mV and about
   +244 ns of margin on the pilot instance; about 2.5 µs per mV): the transfer needs absolute stored voltages, where the
   trim work only needed differences.
7. The analysis script and its self-test (synthetic cases) are committed before this file, on the same branch
   (tooling commits 203cc68f and 1a140c21), before any counted run.

## 6. Organisation

- Frozen tooling and this file on `research/temperature-study`; the v6 code at freeze commit 08a14148
  (`research/campaign-v6-freeze`, restored).
- About ten workers, one evidence branch each, never deleted; each worker branch descends from the plan commit.
- One analysis at the end, rerun on a second machine, byte for byte.
- Cost estimate from the pilot, with −20 °C and arm A at 85 °C added: about 260 core-hours (XOR3 dominates), about
  7 h of wall time on ten 4-core sessions (to be re-estimated with the time base).

## 7. Limits

- Temperature acts on the transistors only. The preset, the dose levels (vinit, vhi, vlo) and the bias current (idis)
  are ideal sources with no temperature coefficient.
- Arm A tests the 27 °C theory with its 27 °C constants, at T: the assumed D4 bound (0.005, already exceeded once on
  XOR3 at 27 °C), the noise allowance behind room at K3, and for XOR3 the fitted timing law with its 1 580 ns margin and
  50 ns guard are not recalibrated. A disagreement or a loss of eligibility at T may come from those constants rather
  than from the cell laws.
- One process corner (tt), the SKY130 Monte Carlo mismatch model, noiseless.
- The 54 instances are those that had room under noise at 27 °C in v6, a favourable subset. The multi-layer groups
  are 7 ANDOR3 and 6 XOR3 instances, tested at 0, 60 and 85 °C in arm A.
- Hot results hold for the duration of the run (a few ms); retention over longer times is not measured. On the
  pilot's own numbers, without refresh a stored memory would lose one dose in about 150 ms at 85 °C and about 6 ms at
  125 °C, so a hot network that must hold its memory needs refresh; that is outside this study.
- This plan was written after the pilot's smoke results on NOT1_47121 were known (B failing between 65 and 70 °C, C
  re-anchoring); the temperature grid was set with that knowledge, which is why the instance is flagged.
- Simulation only.
