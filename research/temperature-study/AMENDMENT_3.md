# Temperature study: amendment 3

**Status: development, not a preregistered campaign.** No tooling file, run, option, date, comparison or record
changes. The workers keep `RUNBOOK_2.sh` and the tooling of the plan commit (c4b2c6d7), and the runbook's guard is
unchanged. This amendment is pushed after the first complete instance (NOT1_10200) and before any other instance runs
its arms. It changes one item of the plan, section 5 item 7 (section 5 below); everything else applies the plan's
section 4 to cases it does not spell out.

## 1. Why

NOT1_10200 is the first instance run in full under `RUNBOOK_2.sh`. Its records show three cases that the plan and
amendments 1 and 2 do not settle in writing:

- a prediction at T that the v6 code does not make;
- a temperature where the read-only probe that the transfer needs has failed;
- step exit codes that hide failures.

The per-worker analysis (`analyze_t.py`, run by the runbook) also stops on one of these cases. NOT1_10200 is the
instance whose records informed the rules below, and the report says so.

## 2. Arm A: a prediction at T that is not made

Stage D at T writes `A_T<T>/D/record.json` and `A_T<T>/D/prediction.json`. The final analysis reads both files for
every expected pair (instance, T) of arm A and classifies the pair as follows.

| What `D/` holds | Classification at T | Eligibility row (all 54) | Agreement row |
|---|---|---|---|
| `record.json` status `done`, prediction made and eligible by the plan's definition (kernel gate and, for XOR3, the timing rule, both at T) | eligible | eligible | compared with N0 at T |
| `record.json` status `done`, and `prediction` null or not eligible by that definition | **not eligible at T** | not eligible (K0 and K3 as recorded) | not in the denominator |
| `record.json` status other than `done`, or a file missing | **not completed** (the status and its log line) | not completed | not completed |

The third row is the plan's section 4 applied unchanged: a run that the frozen v6 code declares failed is not
completed. It is never counted as "not eligible".

**Breakdown of every not-completed count**, read mechanically from the records and shown beside each not-completed
count of arm A:

- (a) a fatal simulator message, or an interrupted transient ("tran simulation interrupted");
- (b) the transient completed but a measurement failed;
- (c) a file missing, or a step cut.

Across (a), (b) and (c), the analysis also gives the number of pairs whose inverter gate at T is done with K0 false.
By the v6 rule, an instance is eligible only if every inverter's K0 holds, so such a pair could not have been eligible
whatever stage D gave. This keeps a completed measurement visible inside a not-completed count.

On NOT1_10200:

- **125 °C: not eligible.** Stage D's status is `done`, `measured` is false and `prediction` is null; the reasons
  include "scan group 0: more than 64 slots" and "no anchors". The inverter gate gives K0 true.
- **−40 °C: not completed, class (a).** Stage D's status is `failed: xc1_0.p`. Its transient
  `tran 1u 0.06256 0 200n` ends with "Too many iterations without convergence / tran simulation interrupted", and the
  failed measurement comes after. The inverter gate at −40 °C is done, with K0 false and K3 false (first failing clause
  `observed:same_sample`).

**Seals and the barrier.** When stage D is done, its prediction file is sealed even if `prediction` is null. The
barrier is then satisfied and N0 at T runs (125 °C here); that N0 run enters no counted row. When stage D has failed,
the chain stops before the seal, the barrier is not satisfied and N0 at T is refused, as designed (−40 °C here). This
refusal is not a further failure.

`analyze_t.py` stops with a `TypeError` (line 179) when `prediction` is null, so no per-worker
`analysis/A_T<T>.json` exists for such a pair. Where stage D failed, the file reads "missing". The per-worker analysis
files and summaries are a convenience for the workers, not counted results. `analyze_t.py` is left unchanged so that
the guard and the running workers are not disturbed.

## 3. Arms B and C: a failed probe

The transfer (PLAN section 3) is computed from the read-only probe at T. When the probe's record status is not
`done`, there is no transfer at that T. The runs B_i, B_ii, C_i and C_ii at that T are then **not completed**, each
with the reason "probe failed" and the probe's log line. This is PLAN section 4 again: no rerun, no change of options,
and no other temperature is dropped. The (a)/(b)/(c) breakdown of section 2 is given for the probes too.

On NOT1_10200 the probe failed at two temperatures, both in `tran 1u 0.06256 0 200n`, both class (a):

- **−40 °C**: record status `failed: xn0.p`. Gmin stepping and source stepping failed, then "Too many iterations
  without convergence" and an interrupted transient; the measurement `r30` that follows is out of interval.
- **85 °C**: record status "failed: fatal simulator message…". "Singular matrix" at several nodes, then "Too many
  iterations without convergence".

In both cases arm A at the same temperature ran its own decks. At 85 °C, where the plan compares arm C with arm A,
this instance therefore has no arm C to compare; that is reported as such. How often a probe fails is reported per
temperature, with the not-completed counts beside every table cell (PLAN section 4).

## 4. Exit codes

A step's exit code is not an outcome. Several steps return 0 although a run inside them failed or was refused. On
NOT1_10200 these are `A_chain_T-40` (stage D failed), `A_n0_T-40` (refused by the barrier), `BC_T-40` and `BC_T85`. As
amendment 2 already requires, the final analysis enumerates every expected cell. It classifies each cell from the
record statuses and the presence of the files, not from the steps' exit codes. For example, the summary's
`eligibility_at_T` has no key at all for −40 °C on NOT1_10200.

## 5. The final analysis: what changes in the plan

PLAN section 5 item 7 says that the analysis script and its self-test are committed before any counted run. That was
true of `analyze_t.py`, but the counted numbers will come from a final analysis script that does not exist yet. This
item therefore changes, under four conditions:

1. **The comparison code stays frozen.** The final analysis imports the comparison code of the frozen `analyze_t.py`
   unchanged (`compare`, `test_reads` and what they call). The new code only does two things: it enumerates the
   expected cells, and it classifies the null, failed and missing cases by the tables of sections 2 and 3. Every
   comparison therefore remains the one committed before the runs.
2. **It is committed before it reads other records.** The script and its self-test (covering the three rows of
   section 2, the failed probe of section 3 and the breakdown) are committed before the script reads any record other
   than NOT1_10200's, and before the other workers start their arms.
3. **It is checked against the frozen script.** For every cell where `analyze_t.py` produced a result, the report
   shows that the final analysis gives the identical result.
4. **The report says how the rules were made.** NOT1_10200 is the instance whose records informed these rules, and
   the report states it.

## 6. What does not change

- The plan, the temperature grid, the arms, the variants, the time base and the comparisons.
- The tooling files and both runbooks, byte for byte.
- The workers' instructions: `RUNBOOK_2.sh` only, the refspec of amendment 2, and one evidence branch per worker.
- NOT1_10200's records, which stay as they were pushed.
