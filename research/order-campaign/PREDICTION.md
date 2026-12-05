# Race-order campaign: R keeps the order, predictions

**Campaign preregistration, frozen.** Frozen on `research/order-campaign-freeze` (commit F, §11); code and text are
recorded in `FREEZE.json`.
- **What is hashed.** Its text is recorded by SHA-256 in the freeze commit, from its first byte to the line before
  the line that begins `## Appendix A`.
- **The publishing commit.** After the rehearsal, a commit that adds only the exclusion list
  (`EXCLUDED_CAMPAIGN.json`) is pushed on the freeze line, with this text byte-identical to the frozen one. That
  commit's hash determines the campaign's seeds (§8), and the draw (`DRAW_CAMPAIGN.json`) is published in the next
  commit.
- **Amendments.** The hashed text never changes. A wrong rule is corrected by an amendment, pushed alone before
  whatever it concerns.

**Earlier work.** The exploration that this campaign confirms is in PR 211 (`research/noise-decided-key`,
`order/PLAN_ORDER.md` and `order/RESULTS_ORDER.md`). It used one mismatch sample (seed 56047) and 40 noisy runs: 17/17
ties and 21/21 late losers were classified correctly, and one incomplete race (run 339) was read as intermediate.
That was development, not preregistered. This file stands alone.

**Words.**
- **A, B**: the two race cells. **R**: the AND/record cell. Each cell is a SKY130 kernel-R learning cell, and the
  three cells of an instance share one mismatch seed.
- **F, s**: in a read, a cell fires (F) or stays silent (s). A silent read writes one dose (about 1.34 mV) into the
  stored voltage; a firing read writes nothing. A cell fires at low stored voltage and stays silent at high stored
  voltage.
- **Instance**: one drawn mismatch seed, giving one A–B–R circuit.
- **Stage D**: an instance's noiseless calibration (§3). It is automatic and identical for every instance.
- **Story**: what happened in a run, read from the reference trace: `tie`, `X_wins_late_loser`,
  `X_wins_loser_air`, `incomplete` or `and_miss` (X = A or B).
- **Class**: what the frozen verifier says from the authorized reads only: `TIE`, `LATE_A`, `LATE_B`, `WIN_A`,
  `WIN_B`, `INCOMPLETE` or `OTHER`.

---

## In one page

**Motivation (not what this campaign tests).** A learning material can write down the order of events by itself,
with no clock, and only where events compete: its "seam". The map of what it remembers about order is the graph of
its competitions, known before it learns. Where nothing competes, order is forgotten, and that is what makes the
record certifiable.

**What this campaign tests** is one seam: two cells racing through a record cell R. It tests whether, once the holder
has made the loser learn late so that the two cells look the same, R's ports still give the order, as read by a
verifier fixed in advance.

**The claim tested** (§1). In transistor-level simulation (§2), among drawn A–B–R circuits that pass the noiseless
calibration, the verifier tells two stories apart: a single winner whose loser was later made to write by its holder,
and a natural tie. In the first story it names the original winner. It does so from the sealed reads of A, B and R
alone, and the prediction is that no counted run is misclassified.

**The instances.** 45 fresh instances. Their seeds come from the hash of the publishing commit (§8), and they are
never extended, replaced or rerun. Each instance is calibrated by stage D. An instance that fails a stage D rule is
**not eligible**, with its cause recorded, and has no noisy run.

**The runs.** Each eligible instance gets 9 noisy runs with the same frozen configuration and calendar:
- 8 **owner runs**: if the race ends with a single winner, the loser receives the holder's learning reads;
- 1 **control run** without owner.
Noise decides each race's story.

**What counts** (§7).
- **Counted owner run**: story `tie` (expected class `TIE`) or `X_wins_late_loser` (expected class `LATE_X`). Any
  other class refutes the prediction. There is no tolerance.
- **Counted control run**: story `X_wins_loser_air` (expected `WIN_X`) or `tie` (expected `TIE`).
- Some refutations do not need the run to be counted:
  - an owner run whose holder failed to land the loser, with a class that names the other cell as winner;
  - any control output `LATE_A` or `LATE_B`, whatever the story.
- Every planned run ends in exactly one bin: counted, out of count (with its story and class), or not completed (with
  its cause).

**Verdicts** (§7).
- **Main claim**:
  - **REFUTED** if any owner run refutes, whatever the counts reached;
  - otherwise **CONFIRMED** if all of these hold:
    - at least 20 eligible instances have both a counted tie and a counted late loser;
    - there are at least 60 counted ties and 80 counted late losers (owner runs only);
    - at most 5 % of the planned runs are not completed;
    - no procedure anomaly (§7); instances of machines removed by a check of §10 do not count;
  - otherwise **NOT REACHED**.
- **Control**: **REFUTED** or **PASSED**, with its number of counted runs.
- Reported side by side: instances drawn (45), eligible, with both stories, not eligible, software failures, and not
  calibrated.

**The barrier** (§9). Each machine passes a blocking machine check and runs stage D for its instances. It then pushes
**one** calibration record commit. No noisy run starts until the runner has fetched that commit; the runs always
use the published calibration (a local copy that differs is restored from it).

---

## 1. Claim and threat model

**Claim.** The claim holds in the simulation of §2 only, and among drawn A–B–R circuits that pass the noiseless
calibration of §3. There, the frozen verifier (§6) classifies every counted owner run correctly:
- a natural tie as `TIE`;
- a single winner whose loser was made to write afterwards as `LATE_X`, X being the original winner.

The verifier is a frozen function of the authorized reads of A, B and R only (§6), taken after writes are closed.
In the owner-less control it gives `WIN_X` (single winner) or `TIE`, and never `LATE_A` or `LATE_B`.

**Threat model of this campaign.** When a race has a single winner, the driver identifies the loser and, after the
race has stopped, applies to it the learning reads planned in §5. This models a holder who knows which side to target
and tries to make it write late. The amplitude and the schedule are fixed before the runs. Once this phase is over,
writes are closed. The verifier receives only the authorized reads of A, B and R, and returns its class before the
reference trace is opened in the analysis.

*Manipulation tested.* The loser ended up writing. Can the verifier distinguish this story from a natural tie and
name the original winner? The owner-less control also measures false accusations of late writing.

*Out of scope.* The campaign does not test:
- the holder's ability to discover the winner from the external pins;
- a power cut;
- the erasure of a start;
- a modification of R or of the verification references;
- an adaptive choice of the schedule to favour A or B;
- other holder amplitudes or schedules, and writes aimed at the winner or at R;
- other corners, temperatures or supplies, device noise instead of the injected noise, and a physical router.

**What the counts can and cannot say.** About 300 counted runs with no error bound the error rate below roughly 1 %
(95 %, rule of three). A single control run per instance is a modest test of false accusations; its count is
reported.

## 2. Circuit, calendar and simulation

- **Cells and simulator.** The cells are `research/circuit/cell.spice` in SKY130 (`sky130_fd_pr` at commit
  `1232782c1b9fab3aacda74d67ce7c92bf7da8105`), typical corner (tt_mm), 27 °C, nominal supply. They are simulated
  with ngspice 42 (binary SHA-256 `820658317b0b54035208da41936fd6871ce924036e5ea4113a4168b821b7fc45`).
- **Deck and session.** `ordeck.py` builds the deck; the simulator session is `research/layered-networks/session.py`,
  unchanged. The mismatch seed is set by `setseed S; reset`.
- **Numerical options.** The deck options are nominal (reltol 1e-4, maximum step 200 ns) for every run and every
  verdict. Boundaries move by a few µV with these settings (`DEV_NOTES.md`), so the results hold for the nominal
  options.
- **Noise.** The noise is the injected noise of `research/circuit/noise.json` (trnoise), about four times the device
  noise. Each noisy run is seeded by its FAKEPID (§4) through the getpid shim `shim.c`. The shim reports the value it
  received, and the analysis checks it against the value expected (§7).
- **Router.** The router is the repository's ideal software router: a fire launches its 0.49-amplitude pulse at the
  first noise-grid date after latch + 0.12 tu.
- **Calendar** (`ordrive.py`): slots are 22 tu apart (tu = 20 µs), on the 0.4 µs noise grid.
  - **Race slots 0–2**: A and B are read jointly (port 1, amplitude 1.0). Each fire of A (B) is routed to R's port 1
    (2). The race goes on while R fires, and stops at the first slot where R is silent. A race that never stops is
    `incomplete`.
  - **Owner slots 3–5** (§5).
  - **Verify slots 6–9** (§6).
- The calendar is the same whatever the story, so the timing does not reveal it.

## 3. Stage D: the noiseless calibration

`calib_order.py SEED` calibrates one instance with no hand step. It writes `calib/SEED/CALIB.json` (every probe,
every value, and the cause if the instance is not eligible), and `calib/SEED/race.json` if it is eligible. The rules
are those in the file's docstring and constants, frozen with it:
1. **Boundaries of A and B** (port 1, amplitude 1.0, slot 0). A boundary is the highest stored voltage that fires.
   It is measured with the gate open, and with the gate sealed at dvf = 0 and at the probe step −0.0146 V. Each
   cell's dose is measured on one silent open read.

   **Race boundaries.** Reading A and B together, as in a race read, moves each one's boundary (by tens of µV on some
   circuits: the first rehearsal found circuits on which a cell placed 30 µV on the firing side of its single-read
   boundary stays silent when both are read). So A and B are also read together (both pulsed in slot 0, gate open,
   no routing): B's boundary with A at its single-read boundary + 30 µV; then, in rounds, A's with B at B's latest
   boundary + 30 µV and B's with A at that new boundary + 30 µV, until B's boundary moves by less than 10 µV (twice
   the bisection resolution) from one round to the next. At most 4 rounds; an instance that has not converged by
   then is ineligible. These are the race boundaries.
2. **Read levels.** For each cell, the vfire step that would shift its sealed boundary by 0.25 and by 0.75 dose, by
   linear interpolation. dvf1 and dvf2 are the means over A and B. With that single pair applied, **both cells must
   move by 0.25 and 0.75 dose within ±0.05 dose**, at both levels.
3. **R placement.** R's coincidence boundary (joint read of both ports at amplitude 0.49, sealed) and R's dose. R is
   placed 1.25 dose below its coincidence boundary.

   **R's coincidence window.** At R's placement, gate open as in a race, R's two ports are pulsed at amplitude 0.49
   with arrival gaps of 0, ±0.1, ±0.2, ±0.26, ±0.3, ±0.36, ±0.4, ±0.6, ±1.0 and ±1.5 tu. Each read must give one of
   two outcomes: R fires and neither port writes (each change of `vstore` within 0.25 dose of zero), or R stays
   silent and each port writes one dose (within 0.25 dose). Any other outcome makes the instance ineligible: for
   instance R firing and still writing a port, which would make the written mark wrong in a race where both cells
   fired (a behaviour seen in the CELL.md model beyond about 1.1 tu, not seen in SKY130 in development). So does a
   firing gap outside the run of firing gaps around 0. The window (the widest firing gap of the grid on each side)
   is recorded.
4. **R's read amplitudes.** For each port, the smallest amplitude at which a read of that port alone fires at R's
   placement, sealed, at dvf1.
5. **Configuration and checks.**
   - A and B are placed 30 µV above their race boundary (silent side). A noiseless read of both together at that point
     must leave both silent.
   - Three noiseless end-to-end runs must give their expected class with the frozen verifier: a tie (`TIE`), A wins
     with no owner (`WIN_A`, B placed 30 µV below its race boundary), and A wins with a late loser (`LATE_A`).
   - The verify reads of those three runs must change no stored voltage by more than 2 µV.

**Bisection.** Every boundary is found by bisection to 5 µV (stored voltage) or 0.0005 (amplitude). The search
intervals (a fixed narrow one first, a fixed wide one on fallback) and the number of probes per round (2 for A and B read alone,
4 for A and B read together, 4 for R's coincidence, 2 for R's amplitudes) are frozen rules, so the result does not depend on the machine.
- Every probe and every fallback is logged.
- A search ends when its bracket is within the resolution. It also ends if a round leaves a transition zone's outer
  probes unchanged, or after 40 rounds. How each search ended is logged.

**Transition zones.** A non-monotonic stretch of a bisection is a transition zone. It is bounded by its two outer
probes that behave as expected, and its width is the distance between them.
- **R's coincidence boundary**: a zone of up to 20 µV is allowed, and the boundary is its midpoint.
- **A and B scans**: a zone of up to 10 µV is allowed, and the boundary is its midpoint.
- **R's read amplitudes**: any observed non-monotonicity makes the instance ineligible. A monotonic bracket is
  accepted at the amplitude resolution.
- A wider zone makes the instance ineligible, with that cause.
- The rule and its diagnostic are in `DEV_NOTES.md`.

**Eligibility and failures.**
- **Eligible**: every step succeeds within these rules.
- **Software failure**: an exception that is not one of these rules (for instance the simulator ending) is recorded
  apart. It is not eligibility: the instance is reported, and has no noisy run.
- **Machine check failure**: a failure of the pinned simulator, models or configuration stops the machine (§9).
- Stage D is never rerun on a drawn instance once its `CALIB.json` is written (§4).

## 4. Noisy runs

`run_instance.py SEED record=REF` first checks the barrier (§9). It then runs, from the frozen `race.json`:
- n = 1–8: owner runs (configuration story "late");
- n = 9: the control run (configuration story "none").

- **Noise seed.** Run n uses **FAKEPID = 100 · S + 60 + n**.
- **Processes and time limit.** Each run is a separate `ordrive.py` process with a time limit of 3600 s (a run
  takes about 5 minutes alone on 4 cores).
- **Output files.** For each run, the runner writes atomically (temporary name per process), in this order:
  - `n.verify`: the verifier's input;
  - `n.seedcheck`: the FAKEPID expected and the one the simulator received;
  - `n.truth`: the reference trace;
  - `n.failed` instead, for a run that did not complete, with its cause.

  A run is completed when its three files are there. Temporary files left by an interruption are removed before the
  run record is committed, and their number is logged.
- **Never rerun, but resumable.** A run with any file already written (`verify`, `seedcheck`, `truth` or
  `failed`) is never run again. A run with no file at all was interrupted before writing anything (for instance by
  a container restart); it is started again and gives the same result, the simulation being deterministic for its
  FAKEPID. The same holds for stage D: an instance with no `CALIB.json` is calibrated from the start, and a written
  `CALIB.json` is never recomputed.

## 5. Owner phase

If the race stopped and exactly one of A and B fired on its last read, that cell is the loser, still in air. The
loser alone then gets one learning read per owner slot (port 1, amplitude 0.95, gate open, no routing), until it is
silent once, for at most 3 slots. Otherwise the owner slots stay empty.
- The amplitude and the slots are fixed in the configuration before any run.
- R's write gate is closed three tu before the slot that follows the race's last slot, so R learns nothing during the
  owner phase.
- Every write gate is sealed two tu before the first verify slot.

## 6. Verifier

`verify_blind.py` is frozen and unchanged from the exploration. Its function `classify` is the verifier; its
function `score` (the exploration's verdict) is not used by this campaign. It reads only the VERIFY line: for A, B
and each R port, whether it fired at level 1 (dvf1) and at level 2 (dvf2), with every write gate sealed.
- **States**:
  - a race cell is landed if it fires at level 2, in air if it is silent at both levels, and intermediate if it fires
    at level 1 only;
  - an R port is written if it fires at level 2, blank if not.
- **Classes**:
  - `TIE`: A and B landed, Ra and Rb blank;
  - `LATE_A` / `LATE_B`: A and B landed, exactly one R port written (Rb written means A won);
  - `WIN_A` / `WIN_B`: the winner landed, the loser in air, the loser's side of R written, the other blank;
  - `INCOMPLETE`: A and B in air, R blank;
  - `OTHER`: anything else.

## 7. Accounting and verdicts

`analyze_campaign.py` is the only script that computes verdicts. Its order of work:
1. Reading of `CHECKS.json` from §10: if the draw does not rebuild, nothing is established. Then inventory of every
   `runs/SEED/` folder. Procedure anomalies are:
   - an unexpected file;
   - a `.failed` file next to a completed run;
   - a run configuration that is not the frozen `race.json` with the run's story.
2. Classification of every `n.verify`. The classes are written to `CLASSES.json` and its SHA-256 is printed.
3. Seed checks. The simulator must have received FAKEPID = 100 · S + 60 + n, as an integer, with no preload warning.
   Otherwise the run is **not completed** (cause "noise seed not applied").
4. Only then are the reference traces read.

**Bins.**
- **Owner runs**:
  - counted if the story is `tie` (expected `TIE`) or `X_wins_late_loser` (expected `LATE_X`);
  - out of count otherwise, each listed with its story and its class: `X_wins_loser_air` (the holder did not land
    the loser within 3 reads), `incomplete`, `and_miss`.
- **Control run**: counted if the story is `X_wins_loser_air` (expected `WIN_X`) or `tie` (expected `TIE`); out of
  count otherwise.
- **Not completed**: no output (a `.failed` file gives its cause), or the noise seed not applied. Listed with its
  cause.
- Every planned run (9 per eligible instance) ends in exactly one bin.

**Refutations.**
- **Main claim**:
  - a counted owner run with a class other than the expected one;
  - an owner run with story `X_wins_loser_air` whose class names the other cell as winner (`LATE_Y` or `WIN_Y`,
    Y ≠ X);
  - an owner run not completed only because its noise seed was not applied, whose class is wrong for a story that
    would be counted. Such a run never counts toward the thresholds.
- **Control**:
  - a counted control run with a class other than the expected one;
  - any control output `LATE_A` or `LATE_B`, whatever its story and its bin (incomplete and not-completed runs
    included).

**Verdicts.**
- **Main claim**:
  - REFUTED if any owner run refutes;
  - CONFIRMED if no owner run refutes and all of these hold:
    - at least 20 eligible instances each have at least one counted tie and one counted late loser;
    - there are at least 60 counted ties and at least 80 counted late losers;
    - at most 5 % of the planned runs are not completed;
    - no procedure anomaly on the instances that count (a removed machine's anomalies are reported only);
    - no failure exposed by the regeneration (§10);
    - the instances of machines removed by §10 are left out of these counts but stay in the 5 % (their planned and
      not-completed runs count), and any refutation their runs hold is kept;
  - NOT REACHED otherwise.
- **Control**: REFUTED or PASSED (n counted).
- A failed check never turns an observed refutation into anything else. If the analysis cannot run to its end,
  nothing is established.

**Also reported:**
- instances drawn, eligible, with both stories, not eligible (with causes), software failures and not calibrated;
- out-of-count stories with their classes;
- races in which R fired with fewer than two arrivals routed to it (flagged);
- R's writes during the race, against the race history: on each port of R, the change of `vstore` between the start
  and the end of the race, counted in that circuit's R dose (stage D), must be within 0.25 dose of the count the reference trace
  predicts (one dose on port 1 for each race slot where A's arrival reached R and R stayed silent, likewise port 2
  for B; none in a slot where R fired). Mismatches are listed, and the largest gap between R's two arrivals in a slot
  is reported. This check reads only reference traces and does not change any verdict;
- cells or ports that fire at level 2 but not at level 1 (the frozen verifier classes them as it is);
- interrupted writes (temporary files), which are not anomalies;
- the largest change, during the verify reads of each noisy run, of the voltage across each integrating capacitor
  (`vstore`, recorded in the reference trace). The raw stored voltage `vmem` carries the injected reference noise
  (a few hundred µV per sample), so `vstore` is the quantity that shows a write (`DEV_NOTES.md`);
- calibration fallbacks and transition zones.

**Expectation (not a prediction).** In the exploration, about 43 % of races were ties, 53 % had a single winner, and
2.5 % were incomplete. At that rate, with 40 eligible instances, about 320 owner runs would give roughly 135 ties and
170 late losers. The chance that an instance with 8 owner runs has no tie is about 1 %.

## 8. Seeds

**The line of commits.** Everything is on the branch `research/order-campaign-freeze`, one commit after the other:
1. the freeze commit F (§11), which holds the frozen code, this text and `FREEZE.json`;
2. the rehearsal's publishing commit, which adds only `EXCLUDED_REHEARSAL.json`, then its draw commit, which adds only
   `DRAW_REHEARSAL.json` (all files are in `research/order-campaign/`);
3. if needed, the same for `rehearsal2` (§11);
4. the campaign's publishing commit P, which adds only `EXCLUDED_CAMPAIGN.json`, then its draw commit D, which adds
   only `DRAW_CAMPAIGN.json`.

The frozen files and this text (up to Appendix A) are byte-identical along the whole line, since each commit after F
adds exactly one file; the final checks verify the line (§10).

**Rules.** For a label (`rehearsal`, `rehearsal2`, `campaign`) with publishing commit P:
- **Exclusion list.** `draw_seeds.py excluded P^ EXCLUDED_<LABEL>.json` (P^ is P's parent): every integer in every
  JSON file under `research/` at P^ (a deliberately wide net that holds every seed and noise seed already published,
  including every earlier rehearsal's draw on the line), and this campaign's development seeds (56047, 61001,
  61003).
- **Draw.** `draw_seeds.py draw P <label> COUNT EXCLUDED_<LABEL>.json DRAW_<LABEL>.json MACHINES`, with COUNT and
  MACHINES 45 and 15 for the campaign, and 15 and 15 for a rehearsal (one seed per machine, so that the rehearsal runs at the
  campaign's scale of machines). For k = 0, 1, 2, …,
  `H = SHA-256(P + "|" + label + "|ORDER|" + str(k))`, read as a big-endian integer, and the candidate is
  `S = 10000 + (H mod 90000)`, with P the full hash. A candidate is kept if:
  - it is not in the exclusion list;
  - it was not already kept;
  - none of its noise seeds 100 S + 60 + n (n = 1–9) is in the list.
- **Split.** Seeds are dealt round-robin in draw order: counting from i = 0, seed i goes to machine
  K(i mod MACHINES + 1).
- **Residual risk.** A publishing commit could in principle be recreated until its seeds suit someone. Judging a
  single seed costs a 30-minute calibration, which makes this impractical; the risk is noted.

## 9. Machines, records and barrier

15 machines, K01–K15 (also 15 for a rehearsal, one seed each), each a fresh session starting from the draw commit and pushing to its own
branch `research/order-campaign-<label>-<P8>-Knn`, P8 being the first 8 hex digits of the publishing commit (so each
draw has its own branches, and a superseded rehearsal's branches never meet the next one's). Each machine runs `run_machine.py Knn DRAW_<LABEL>.json` in the
background, following `MACHINE_PROMPT.md`. Only one copy runs at a time (a lock). After an interruption, the same
command resumes (§4): if the machine's branch already holds a record, the work tree is brought to it and nothing
published is recomputed. A failure to reach origin is never taken for a missing branch: the machine stops and is
started again later. Its steps, logged in `machine_log/Knn.txt`:
1. runs `machine_check.py Knn`, which is blocking. It checks:
   - the pinned simulator and models;
   - the shim, compiled from the frozen `shim.c`, with its SHA-256 recorded;
   - a byte-identical replay of the frozen reference noisy run (seed 56047, FAKEPID 5604799,
     `reference/ref56047.out`).

   A machine that fails runs nothing, and its instances are reported as not calibrated (machine check failed). On
   every later start of the same machine (a resume, possibly on a new host), the reference replay is run again
   before anything else and must pass; its record is kept in `machine_log/` and committed with the run record;
2. runs stage D for its instances;
3. pushes one **calibration record commit**: `machine_check/Knn.json`, `machine_log/Knn.txt` and `calib/SEED/` for its
   instances;
4. runs `run_instance.py SEED record=origin/<its branch>` for each eligible instance. The runner fetches the record;
   a local calibration file that differs from the record is restored from it (and the restoration logged), so the
   runs always use the published calibration;
5. pushes one **run record commit**: `runs/SEED/`, `machine_log/Knn.txt` and the restart checks.

**Rules for every machine.**
- A machine never modifies another machine's files, never reruns or replaces a seed, and makes each record commit
  once (a record made but not pushed is pushed again, never made twice). Pushes are plain: no force, no merge. The
  machines' own record pushes are covered by the owner's go for the rehearsal or the campaign.
- No output of any noisy run is looked at before the cutoff.
- **The cutoff.** The machines' phase ends when every machine has printed `finished` or has stopped after the same
  error twice, or 6 hours after the first machine session was started, whichever comes first. The machine sessions
  are then stopped, and `cutoff.py <label> D` records the tip of every record branch in `CUTOFF_<LABEL>.json`, in a
  commit whose parent is the draw commit D and which adds only that file, on `research/order-campaign-<label>-<P8>-cutoff`.
  It is run once, with `push`, as soon as the machines' phase ends: the owner's go for the rehearsal or the campaign
  covers this push, given in advance, so that the regenerations (which have 3 hours from the cutoff commit) never
  wait for it. The regeneration and the checks read every record branch at that commit only;
  later pushes are ignored.
- A machine with no record branch at the cutoff is lost: its instances are reported as not calibrated. A machine
  whose branch holds the calibration record but no run record keeps its instances: their runs are not completed and
  count in the 5 % of §7. Nothing is replaced.

## 10. Final analysis and checks

**Regeneration.** After the cutoff, one fresh session per machine, starting from the draw commit, runs
`regen_machine.py Knn <label> C` (`MACHINE_PROMPT.md`), where C is the cutoff commit. At every start it first runs
the machine check on its own host (if that fails, nothing is regenerated and the session reports; the regeneration
is then run on another host). **End of the regeneration phase:** a machine whose regeneration has failed with the
same error on two hosts, or whose regeneration commit is dated more than 3 hours after the cutoff commit, has its
regeneration missing, and the checks below remove the machine. It reads that machine's files at its cutoff commit and pushes `regen/Knn.json` (with
its host check) to `research/order-campaign-<label>-<P8>-regen-Knn`:
- the machine's first eligible instance in draw order (or, if none, its first drawn instance with a published
  calibration) is calibrated again; its `CALIB.json` must equal the published one except for the field `seconds`,
  and its `race.json` must be byte-identical;
- among the machine's counted owner runs (story `tie` or `X_wins_late_loser`, noise seed checked), the tie and the
  late loser with the lowest (draw order, n) are run again and must give byte-identical `n.verify` and `n.truth`. A
  machine with no such run has nothing to compare here;
- every run of the machine's eligible instances that is not completed at the cutoff and has a published
  configuration is run again. If such a replay completes with a story that would be counted and a class that would
  refute (§7), it is an **exposed failure**: CONFIRMED is then not allowed (a failure reported for a run that in fact
  completes would hide a refutation). A run with no published configuration is recorded as not started. A run that
  completed but is not completed only because its noise seed was not applied is not run again (§7 already reads its
  story and class).

**Checks.** Then, on a machine that ran no stage D and no noisy run,
`check_campaign.py check <label> F P D C ROOT` reads every input from git, gathers the branches at the cutoff, and
writes `ROOT/CHECKS.json` (ROOT must start empty), including the draw verified from git; `analyze_campaign.py ROOT`
then runs once, taking the drawn seeds from `CHECKS.json` only. Each check, with its
consequence:
- **Global** (a failure: nothing is established):
  - `FREEZE.json` matches the freeze commit;
  - P, D and C each have the expected parent (D's is P, C's is D) and each adds exactly its one file;
  - P descends from F, and the commits from F to P's parent are exactly the rehearsals' publishing and draw pairs,
    each adding its one file, the first one's parent being F, the k-th pair being the k-th rehearsal's: none before
    the first rehearsal, one before `rehearsal2`, at least one before the campaign;
  - the frozen files and this text at P match `FREEZE.json`;
  - the exclusion list and the draw rebuild identically, and the draw has its label's size.
- **Per machine** (a failure removes that machine's instances), at its cutoff commit:
  - its branch starts from the draw commit and holds exactly one calibration record and at most one run record, in
    that order, and nothing else;
  - every frozen file matches `FREEZE.json`;
  - its machine check passed, and its last machine check at restart (if any) passed: a host that fails its check
    computes nothing, so an earlier failed restart check followed by a passed one is reported only;
  - its regeneration exists, is of that commit, and passed; its branch holds exactly one regeneration commit on the
    draw commit, made with frozen files that match `FREEZE.json`.
- **Reported** (not a removal): every `BARRIER` line of each machine's log at its cutoff commit (a calibration file
  restored by the barrier, a stop in the rehearsal, §11), in `CHECKS.json`.
- The runs' configurations are checked against the committed `race.json` by the analysis (§7).
- **Effect of a failed check.** A removed machine's instances leave the counts but stay in the 5 % (planned and
  not-completed runs), and its procedure anomalies are reported only; so a failed check can only lower a verdict: CONFIRMED becomes NOT REACHED if
  the remaining instances miss a threshold, and PASSED is reported with the reduced count. A failed check never
  raises a verdict and never cancels a refutation: refutations held by a removed machine's runs are kept.

## 11. Rehearsal and freeze

- **Freeze.** The code and this text are committed on `research/order-campaign-freeze`; then
  `check_campaign.py manifest FREEZE.json <that commit>` gives the SHA-256 of every frozen file and of this text (up
  to Appendix A), and `research/order-campaign/FREEZE.json` is committed alone on top: that commit is F.
- **Rehearsal.** Its publishing and draw commits follow F on the line (§8, label `rehearsal`, 15 seeds on 15
  machines), and it runs following §9–§10 exactly, cutoff, regeneration and checks included. It tests the procedure,
  not the claim.
- **Coverage.** The rehearsal must reach at least 3 eligible instances, one counted tie and one counted late loser.
  Otherwise a further set is drawn, with the label `rehearsal2`, by a publishing and a draw commit on top of the
  first rehearsal's draw commit. If `rehearsal2` also misses the coverage, a new freeze is made (there is no third
  rehearsal set).
- **Stop rule.** Any of the following stops the campaign; its cause is studied and a new freeze is made:
  - a wrong class on a counted rehearsal run, or an exposed failure;
  - a barrier failure, or a calibration file restored by the barrier;
  - a not-completed run (including noise seed not applied);
  - a software failure;
  - a regeneration or reference-replay mismatch, a removed or lost machine, or a failed global check;
  - a time-limit hit;
  - an analysis crash or an accounting mismatch;
  - a mismatch between R's writes and the race history (§7, "Also reported").

  An ineligible instance is not a failure.
- **A new freeze** is made on the same branch, after the superseded line: its first commit moves the superseded
  line's `FREEZE.json`, `EXCLUDED_*.json` and `DRAW_*.json` to `superseded/<n>/` (n = 1, 2, …; the cutoff files stay
  on their own `-cutoff` branches) and brings in the corrected code and text; then `FREEZE.json` is committed alone on top, and that commit is the new F.
  The superseded draws stay under `research/`, so their seeds stay in every later exclusion list. Nothing is deleted
  and nothing is rewritten.
- **Reporting.** Any rehearsal incident, and the change made after it, is reported with the campaign's results.
- **The owner's go.** The campaign's publishing commit is made only after the owner has read the rehearsal's report
  (its cutoff, regeneration, checks and analysis, all clean under the stop rule) and given his go. The line check of
  §10 proves that a rehearsal draw exists; that the rehearsal passed rests on this go, which is recorded in the
  campaign's report.
- **Publishing.** Then the campaign's publishing commit P and draw commit D are made on the line (§8), each pushed
  alone; P's hash gives the campaign's seeds.

---

## Appendix A. Frozen files (filled at the freeze)

Recorded in `research/order-campaign/FREEZE.json` (`check_campaign.py manifest`): the SHA-256 of this text up to
this appendix, and of every file in `check_campaign.py`'s FROZEN and SHARED lists: in `research/order-campaign/`,
`ordeck.py`, `ordrive.py`, `shim.c`, `verify_blind.py`, `calib_order.py`, `run_instance.py`, `analyze_campaign.py`,
`draw_seeds.py`, `machine_check.py`, `run_machine.py`, `regen_machine.py`, `check_campaign.py`, `cutoff.py`,
`MACHINE_PROMPT.md`, `reference/ref56047.out`,
`reference/ref56047_race.json`; and the shared files `research/layered-networks/session.py`, `deck.py`, `config.json`,
`research/circuit/cell.spice`, `blocks.spice`, `noise.json`, `spiceinit.txt`.
