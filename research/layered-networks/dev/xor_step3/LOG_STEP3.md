# XOR step 3: operations log (to be pushed with the seal)

Entries as relayed by the coordinator; times UTC, 2026-11-29. Each entry is checked against the helper branches when
they are pushed.

## Rules in force

- **Attempt definition (rule effective 06:52:50Z, all five machines).** An attempt counts from the start of stage D. A
  stop before D for a launch defect documented at the time may be relaunched on the same machine only after the
  coordinator's timestamped OK. Any stop after D started falls under PLAN_STEP3 §7.

## Events

- **06:33:39–40Z.** All five machines restarted, before any step-3 calibration. All chain checks passed after the
  restart.
- **06:42:41Z, H1, 51105 and 86904.** Operator stop during the inverters step; no stage D had started. Relaunched at
  06:42:46Z. Owner decision at 06:52:50Z, taken before any D result of these seeds existed: "operator stop before D, not
  an attempt, not used"; the relaunch is accepted. **Deviation:** the relaunch was made without the coordinator's prior
  OK. Evidence: calib_H1/aborted_launch_not_used/ (research/xor-step3-helper-H1 at 452b6d79).
  - **The owner's ruling time is 2026-11-29T06:52:50Z.** It is not in H1's batch: H1 probably never received the
    coordinator's 06:53Z conditions, given the delivery lag (below).
  - **Gap (a), the label.** aborted_launch_not_used/XOR3_51105/D_TIMING and XOR3_86904/D_TIMING are labelled "attempt
    1". Under the owner's rule of 06:52:50Z this launch is NOT an attempt: "operator stop before D, not an attempt, not
    used". The official attempt for 51105 and 86904 is the relaunch of 06:42:46Z.
  - **Gap (b), the delay.** aborted_launch_not_used/WHY.txt says the stop came "9 s after launch". The correct figure is
    20 s (launch 06:42:21Z, stop 06:42:41Z), as calib_H1/README.md says.
- **H5, s1/s2.** They run inside a harness background task with a cut at about 2 h (about 08:45:20Z). Nothing was
  stopped. If they are cut, it is a §7 interruption. For s3/s4, chain.sh was replaced atomically with a guard so that
  they launch detached; hashes and diff in calib_H5/OPS_NOTE.txt.

- **Message delivery to helpers lagged by up to about 1.5 h.** H4 received the coordinator's 06:4x messages only at
  08:32Z.
- **Stage-D durations, final.** All 20 official D attempts finished with rc 0 and status done, in 2733.9–3654 s (the
  coordinator's 08:36Z figure, 2734–3333 s, was partial; H5's 84377 and 75187 took 3587 and 3654 s). No timeout, no
  interruption, no reassignment. uptime -s on every COMMANDS.log is the 06:33:39–40Z restart, so no container was lost
  during the calibrations.
- **H1 branch.** research/xor-step3-helper-H1 = 452b6d79, verified by the coordinator: 1 commit on 8da07aff, 109 files
  in calib_H1/, SHA256SUMS 5571002f…, static_sha256 eaa2aba9…, CHAIN_CHECK PASS; 51105, 86904, 58325, 96590 all done,
  no solo, D under the timeout. The aborted launch shows START inverters and no START D, no inverter_gate.json, no D/,
  and uptime -s unchanged.

## Integrator's verification of the five calibration branches (done before the seal)

Each branch fetched by name; H1 452b6d79, H2 86e2fdfa, H3 1e7804f8, H4 343f4f9d, H5 3eb828dc.
- One commit each on 8da07aff, author and committer the owner, one-line subject, no body; the diff touches only
  xor_step3/calib_Hn/ (109, 107, 103, 97, 99 files).
- `sha256sum -c SHA256SUMS.txt` passes on all five, no unlisted file, no e-mail in any file.
- The three command lines (deck, inverters, D) of all 20 COMMANDS.log are identical once the seed and the local path
  prefixes are normalised (one distinct form each); D runs under `timeout -k 10 7200`; no solo argument anywhere.
- static_sha256 = eaa2aba92cceebf34b38a50c8e3f3ffc9079cbf201c606eaedc2faddaeb14021 in all 5 ENV.json and all 20 COMMANDS.log.
- CHAIN_CHECK: XOR3_88529 case 3 reproduced on all five (replay.json identical to the published one; raw data identical
  apart from the Date line); explicit PASS lines on H1, H3, H4.
- The H1 aborted launch (aborted_launch_not_used/) and H5's OPS_NOTE.txt match the entries above: H5 killed nothing
  (06:50Z "NOT SAFE, nothing killed"); chain.sh was swapped at 07:02:55Z with the coordinator's OK of 06:50:51Z.
- D_TIMING_STEP3.json is built from the 20 COMMANDS.log by build_timing_step3.py (one official attempt per seed).

## Checklist used for the verification

- COMMANDS.log argv identical on all machines apart from the seed and local paths.
- static_sha256 of every ENV.json = eaa2aba92cceebf34b38a50c8e3f3ffc9079cbf201c606eaedc2faddaeb14021 (as out_K01/ENV.json);
  LAYERED_ENV_SHA256 is each machine's own ENV.json and differs by machine and boot.
- CHAIN_CHECK.txt on every machine (and after any container loss).
- D_TIMING: every attempt, its start, end and cause; the 7200 s timer; the two-at-a-time load.
- The H1 aborted launch and the H5 OPS_NOTE as described above.

## Owner decisions, 2026-11-29T09:16:18Z (coordinator's session), before any replay

Taken after the calibrations and the seal (f446b5ee), with the per-range prediction totals known, and before any replay.
Applied locally in new commits on top of f446b5ee; no amend.
1. **43683 c1_1 is kept in both analyses and labelled.** Its need is {"0": 1}, so its third read (the slot-2 read that gives
   m_cal = 396 ns) is its second F read, not its first. flag_step3.py adds "flag": "need1_third_read_is_second_F" and a
   "flag_note" to its 28 entries in PREDICTION_STEP3.json (calibration 1, control 1, readings 24, complement 2); nothing
   else in the file changes (sealed 69090fe8…, labelled a36253b1…). PLAN_STEP3.md §2 is not changed.
   analyze_step3.py gives every tally with all 34 cells and without the marked cell.
2. **The zero-separation control stays exactly as PLAN §4 says.** Pass = F (the calibration's symbol) with the latch delay
   within 0.1 µs; otherwise a flagged failure, and the cell stays visible. No special case for 86904 c1_1 (m_cal 14).
3. **OWNER_CRITERION_STEP3.md.** The owner's personal decision rule for what follows step 3, verbatim, with precisions
   (a)–(c). It is not part of the plan, which stays descriptive.
4. **The owner's table in analyze_step3.py.** Per range, on the primary 34 cells with the frozen variant: the cells with an
   F call, with an s call, with abstentions only, and with at least one error; then the criterion's inputs, evaluated
   mechanically. Given with all cells and without 43683 c1_1 and 86904 c1_1. It describes and decides nothing.
5. **Tests on synthetic replays only**, built from the m_cal values of PREDICTION_STEP3.json:
   - a control failure on 86904 c1_1 plus an F call observed s at 1.6 µs (88401 c1_1);
   - every zone reading F, so the confirmed silences are all above 2.0 µs;
   - one missing replay at 1.6 µs, which leaves the "no error" input null.

## Additions agreed with the two auditors (coordinator, 2026-11-29T09:22Z), before any replay

These stay within the owner's decisions of 09:16:18Z; the owner sees them before approving the seal push. They are new
local commits on top of 415c3561.
- **A. OWNER_CRITERION_STEP3.md** is now in three parts under the same header:
  - (i) the owner's text, written 09:13:28Z, with precisions (a)–(c) of 09:16:18Z;
  - (ii) the reading adopted by the two auditors: the reference tally includes 43683 c1_1 and any control-failed cell,
    the tallies without them are information only; the error definition; unverified readings;
  - (iii) what was known then: the calibrations and the per-range prediction totals, no replay.
- **B. The owner table in analyze_step3.py:**
  - the K0 secondary (26 cells) beside the primary (34);
  - informative variants without 43683 c1_1, without 43683 c1_1 and 86904 c1_1, and without the cells whose zero
    control FAILED (taken from the control results);
  - the all-cells tally labelled as the reference everywhere (keys reference_all_cells / informative_*).
- **C. Dry run on FABRICATED observations** (dryrun_step3/, every input named FABRICATED):
  - observed = the variant's call everywhere, abstentions observed F, plus five plants: F→s at 1.6 µs, s→F in the
    widened range, a failed control on 86904 c1_1, one missing zone reading, and an error on 43683 c1_1;
  - EXPECTED.json was written by hand before the run (sha256 f8b286f0…);
  - check_dryrun.py compared 482 fields with 0 differences on the first run, and no fix to analyze_step3.py was needed.
- **D. Replay gate.**
  - Replays start only after the seal is pushed and verified by the audit.
  - Each machine must give the ps-line proof of a detached launch before its replay starts.

## The audit's further additions (coordinator, 09:23–09:26Z), before any replay

These are new local commits on top of 4937c182. The earlier commits are not amended.
1. **Reference wording.** analyze_step3.py writes a "reading_rule" and prints it, and OWNER_CRITERION_STEP3.md (ii) says
   the same: reference_all_cells is the REFERENCE, and every informative_without_… variant is information only and can
   neither rescue nor create a failure. There are three informative variants:
   - without 43683 c1_1;
   - without 43683 c1_1 and 86904 c1_1;
   - without the control-failed cells.
2. **More dry-run scenarios**, each with a hand-written EXPECTED file:
   - S2, an s→F error in the widened range only: no_error stays true, and the error shows in the widened column;
   - S3, a zone error on 43683 c1_1 only: the reference is false, and the variants without the cell are true;
   - S4, an unverified call outside the zone: no_error stays true, not null.
   - S1 (the five plants) also gets a hand-written near-threshold expectation.
3. **No float comparison.** Readings match replays on the integer key (seed, cell, p1 ns, p2 ns), with
   p_ns = round(1000 × date):
   - the prediction side uses the sealed reading's "dates_p1_p2_us";
   - the replay side uses "times_us", already checked against the slot-2 arrivals in integer ns.
   The ranges use the sealed "part" and "range" fields, and the separation as round(10 × "sep_us").
4. **No cell has both an F and an s call at 0.8, 1.6 or 2.0.** analyze_step3.py asserts this on every run and states
   it in the table legend; in the widened range one cell can count under both.
5. **Folder renamed** dryrun_step3/ → dryrun_SYNTHETIC_not_replays/, with one sub-folder per scenario. run_dryrun.sh
   rebuilds the fabricated inputs and checks them byte for byte, runs the analysis, and compares with EXPECTED.
   Result: S1 485 fields, S2 55, S3 60, S4 37, all with 0 differences on the first run.
6. **Near threshold (second auditor).**
   - In the zone, every variant call within 100 ns of its threshold (F < 150 ns, s > −250 ns) is listed with its
     predicted margin, observed symbol and observed margin.
   - On the sealed file there are six rows: 43683 c1_0 at 0.8 µs, +96.69 ns; 84620 c1_0 at 1.6 µs, −236.25 ns;
     88401 c1_1 at 2.0 µs, +63.55 ns; each in both orders.
   - They are written in OWNER_CRITERION_STEP3.md (iii) before any data.

## Independent cross-check by the second auditor (reported by the coordinator, 09:25:58Z), before the seal

The second auditor (session_01TzF7ZUAahYPJ4HiW67EjSv) had read access from the owner, and recomputed everything from the
raw simulator journal: D/session.log, with the arrivals from the alter commands and the latch from the slot-2
"when v(xc1_X.p)=0.9 rise=1" measure. The auditor cross-checked the symbols with D.log, without seeing the first audit's table,
PREDICTION_STEP3.json or analyze_step3.py.

Results, all with no difference:
- the 34 m_cal agree cell by cell;
- the same 6 no-prediction cells, all with the word "sssFF";
- 43683 c1_1 is the only cell with the word "sFF"; the other 33 are "ssFF";
- the draw is reproduced, and so is the assignment;
- the per-range F / s / abstain totals agree in both the primary (34) and K0 (26) analyses, and so do the near-threshold
  margins.

Declared limits: K0 eligibility was read from D.log, not recomputed; latch precision is 1 ns.

m_cal has now been computed three times, by three independent paths, with no difference.

- **Integer arrival check (09:4xZ, integrator, before any replay).** Reading analyze_step3.py back showed one float
  comparison left: the replay's times_us were checked against the slot-2 arrivals with round(x, 3). The check is now in
  integer ns, `arrivals − T == round(1000 × times_us)`. The dry run was rerun: S1–S4 still give 0 differences, and every
  output is byte-identical.

## The audit's last items after its favourable pre-push review (coordinator, 09:42:38Z), before any replay

New local commit on top of 082ed40f.
- **Two more isolated scenarios.** Their EXPECTED files were written by hand from my own derivation, before the run.
  - S5, a single missing zone reading and no error: no_error null, 1 unverified call, 0 error cells.
  - S6, every zone s call observed F: no_error false, correct s in the zone false, confirmed silences only above
    2.0 µs true. Error cells per range: primary 1 / 7 / 8 / 0, K0 0 / 5 / 6 / 0.
  - Both agree with the audit's values, which were used only for cross-checking afterwards.
- **Unmatched replay observations.** analyze_step3.py now counts and lists every usable replay observation whose integer
  key matches no sealed reading (unmatched_replay_observations); such observations are never scored.
  - Each scenario has an EXPECTED_unmatched.json with count 0; the existing EXPECTED files are unchanged.
  - Checked once on a scratch copy, not committed: one injected off-grid observation is counted as 1.
- **Owner's text.** In OWNER_CRITERION_STEP3.md (i), the typographic apostrophe of « d’erreur » (U+2019) is restored.
  It is the only apostrophe in the owner's French text.
- **The control-failed variant, stated explicitly** (coordinator 09:27Z, item 6). Only a control result "FAIL" excludes a
  cell from it. A cell whose control reading is missing stays flagged under PLAN §4 but is not excluded. This is written
  in the analyze_step3.py docstring and in OWNER_CRITERION_STEP3.md (ii).
- **Dry run S1–S6** (S1_planted is the coordinator's "scenario 0"): 486, 56, 61, 38, 82 and 103 fields, all with 0
  differences on the first run.
  - S1–S4's FABRICATED_OBSERVATIONS.json changed only in their recorded "rule" text, because the generator's docstring
    grew. Their replays are byte-identical.

## Replay reassignment from H2 (owner decision, before any moved run)

**The owner's message**, received in the coordinator's session between 13:08:38Z and 13:10:13Z (the exact second is
not available), verbatim:

« ok on peut donner des graines de H2 à H3 alors? je suis pour vois comment avec lauditeur stp »

**PLAN §7 departure.** This departs from the PLAN §7 sentence "Replays go to the machine that holds the official
calibration."

**Reason.** H2 has been about 1.8 times slower since its 10:02:04Z container restart.
- The chain check (XOR3_88529 case 3) took 11 min 53 s on H2, against 6 min 51 s on H4.
- The replays ran about 14.5 min per batch of 4 on H2, against about 7.75 min on H5.
- Results are unaffected: the computation is deterministic and deck_identical is true.

**The audit's conditions.**
- Only WHOLE seeds with no START line move.
- 88401 goes to H3.
- 97683 goes to H4 only if H2 confirms the hand-over by 13:30Z; otherwise it stays with H2.
- 66072 and 79439 stay with H2.
- H2 skips a moved run through a marker file runs/<name>.end ("MOVED_TO_Hx ..."), checked at the start of each run,
  without stopping its runner. The markers are later filed in moved/.
- The receiving machine:
  - extracts H2's instances from the public commit 86e2fdfa and checks them against calib_H2/SHA256SUMS.txt;
  - uses the same driver and freeze;
  - checks coverage of the 54 sealed entries before launching;
  - works in a separate folder, from_H2_XOR3_<seed>/.
- No moved run starts before H2's written confirmation.
- If a reading arrives twice, both copies are published, and analyze_step3.py requires them to agree (it stops if two
  usable replays of the same reading differ in symbol or latch).

**Seed 88401** (coordinator's text, written before any result; logged 2026-11-29T13:13:24Z). "Seed 88401 carries the owner
criterion's most exposed reading: c1_1 at the 2.0 µs complement, call F, +63.55 ns. It will be produced on H3 from H2's
official calibration, under the §7 deviation the owner decided at about 13:10Z. No one has read any result. The move is
neutral because:
- the chain check is byte-identical on H2 and on H3;
- deck_identical is required for every run;
- the instances come from the public commit 86e2fdfa;
- the zero-separation control of 88401, played on H3 and compared with H2's calibration (same symbol, delay within
  0.1 µs), is the plan's own test for this."
(The integrator has not re-checked the H2/H3 chain-check comparison itself; it is the coordinator's statement.)

**Outcome** (times from the coordinator, 14:20:38Z):
- H2 placed its markers at 13:18:43Z and confirmed the hand-over in writing at 13:19:07Z.
- First moved runs: 13:19:46Z on H3 (88401), 13:21:30Z on H4 (97683). Both started after H2's confirmation.
- Last moved runs ended at 14:11:18Z on H3 and 14:08:13Z on H4.
- H3's container restarted at 13:19:31Z. Its chain check passed in the new container, from 13:20:14Z to 13:27:30Z.
- Integrator's check of the pushed replay branches, from file paths only (no replay.json opened):
  - the branches are H1 2fa13d25, H2 d82ab936, H3 42b344e9, H4 343915c7 and H5 5207ad4e;
  - they hold 540 step-3 replay.json files, 108 / 54 / 135 / 135 / 108;
  - the files cover the 20 drawn seeds × 27 cases exactly once, with no duplicate and no gap;
  - the only seeds outside their drawn helper are 88401 (H3, from_H2_XOR3_88401/) and 97683 (H4,
    from_H2_XOR3_97683/).
