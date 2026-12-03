# Temperature study: amendment 4

**Status: development, not a preregistered campaign.** This amendment fixes a tooling defect that stops arm A on every
ANDOR3 instance. It adds two files (`tchain2.py`, `ARMA4.sh`) and changes the final analysis (`final_t.py`) so that it
reads them. No frozen tooling file and no runbook changes. The temperatures, the arms, the comparisons and the rules
of the plan and of amendments 1 to 3 are unchanged.

## 1. The defect

`tchain.py chain` always passes `inverters=OUT/inv/inverter_gate.json` to stage D and to `stage_d7.py augment`. But it
skips the inverter step when the spec has no front inverter, so for ANDOR3 (`"front": false`) the file never exists.
Stage D runs to completion. Then `stage_d7.py augment` stops with `FileNotFoundError` on that file. There is no V5
prediction, no seal and no barrier, so N0 at T is refused, as designed. The chain's exit code is 0, which hid the
failure.

It was found on ANDOR3_19605, the first ANDOR3 instance run in full. At 0, 60 and 85 °C, `A_T<T>/v5.log` ends with
that error. The same error ends `T27/v5.log`. Control 1 is not affected, because `sealcheck` builds its own V5 and seal
without the `inverters=` argument when no published inverter gate exists. On ANDOR3_19605 the seal it built was
byte-identical to the published one.

The pilot ran NOT1 only, and controls 1 to 4 do not use the chain's own V5, so nothing caught the defect before.
Arms B and C do not use the arm A chain and are not affected. NOT1 and XOR3 have a front inverter and are not affected.

## 2. The fix

- **`tchain2.py`** is `tchain.py`'s `chain` with one difference: the `inverters=` argument is passed only when the spec
  has a front inverter. This is how campaign v6 ran ANDOR3, and how control 1 runs it. Every other step, argument,
  record and stop rule is `tchain.py`'s own, imported unchanged.
- **`ARMA4.sh`** is `RUNBOOK_2.sh`'s arm A section for one ANDOR3 instance, run after `RUNBOOK_2.sh` has ended for
  that instance:
  - it uses `tchain2.py`'s chain at 0, 60 and 85 °C, in new folders and steps (`A4_T<T>`, `A4_chain`,
    `A4_sealpush`, `A4_barrier`, `A4_n0`, `A4_check`);
  - the seals at T are committed and pushed before any network run at T, and the barrier requires them;
  - N0, the deck check and the per-run analysis are `tchain.py`'s and `analyze_t.py`'s, unchanged;
  - the records and the trace list follow `RUNBOOK_2.sh`'s rules;
  - it has its own guard: the frozen tooling at the plan commit, each new file touched by one commit, and the executed
    script identical to the committed one;
  - it refuses to run for a NOT1 or XOR3 instance, while `RUNBOOK_2.sh` is still running, or when the controls failed.
- `RUNBOOK_2.sh`'s own `A_T<T>` attempt stays as it is. No ended step is run again: arm A is redone under new names
  and is declared here.

## 3. What is counted

For ANDOR3, `final_t.py` reads arm A from `A4_T<T>` and its `A4_` steps, with the classification of amendment 3,
section 2. It reports `RUNBOOK_2.sh`'s `A_T<T>` attempt beside each cell and never counts it. An instance for which
`ARMA4.sh` has not run has arm A "not completed" (class c). The identity check also covers the worker's
`analysis/A4_T<T>.json`. The self-test gains one case.

`final_t.py` changes after its commit 757eea46. At the time of this change it had read only NOT1_10200's records
(amendment 3, section 5, condition 2). The report cites the final version.

## 4. Order of work

- **ANDOR3_19605:** `RUNBOOK_2.sh` finishes arms B and C, then `ARMA4.sh` runs.
- **The other six ANDOR3 instances:** `RUNBOOK_2.sh` (its arm A stops at v5 again, as above), then `ARMA4.sh`.
- `ARMA4.sh` is extracted from `research/temperature-study` and run as is. The evidence branches are not merged with
  it.

## 5. Two other points, recorded here

- When there was no seal at any T, `RUNBOOK_2.sh`'s `A_sealpush` committed nothing and still pushed the branch.
  `evidence/temperature-study-W07` was created at e52385ba with no seal commit, and `A_sealpush.commit` names
  e52385ba. This changes no record. `ARMA4.sh` commits and pushes only when a seal exists.
- From 3 December, around 18:00 UTC, the workers start each instance as a detached process and watch it, because the
  tool that started it otherwise stops any command after 2 h. They also record memory and load once a minute, to
  diagnose the platform's restarts. Neither change affects any run or record.
