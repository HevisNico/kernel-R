# Temperature study: amendment 2 (before any counted run)

**Status: development, not a preregistered campaign.** This amendment is committed with `RUNBOOK_2.sh` on
`research/temperature-study`, on top of the amendment 1 commit `93b9b6e5`, before any counted run. No tooling file
changes. `PLAN.md`, `AMENDMENT_1.md` and `RUNBOOK.sh` are not edited. Where this file and an earlier one differ, this
file applies.

## 1. Preparing the worker's clone

A worker clones the branch alone:
`git clone --single-branch --depth 50 --branch research/temperature-study <repository>`. A plain clone fetches every
evidence branch, which is more than 23 GB.

In such a clone, `git fetch origin evidence/campaign-v6-…` writes only `FETCH_HEAD` and creates no
`origin/evidence/campaign-v6-…` ref (git 2.43). The configuration step then finds no machine and stops with exit 1
before any step. This is a failure that runs nothing. Before the first run, in the worker's clone:

```
git config --add remote.origin.fetch '+refs/heads/evidence/campaign-v6-*:refs/remotes/origin/evidence/campaign-v6-*'
```

With this refspec, each named fetch of the runbook creates its `origin/evidence/campaign-v6-…` ref, and only the
branches named are fetched. The failure and the fix were both reproduced on a fresh single-branch clone (git 2.43.0).

## 2. RUNBOOK_2.sh supersedes RUNBOOK.sh

`RUNBOOK.sh` is superseded and is not to be run. `RUNBOOK_2.sh` differs from it in two places only:
- **The records commit** excludes, for each stage D, three kinds of file of the inverter gate:
  - the raw SPICE traces (`inv/**/trace.txt`);
  - the ngspice logs (`inv/**/ngspice.log`);
  - the copied decks (`inv/**/input.spice`).
- **The guard** names `RUNBOOK_2.sh` and `AMENDMENT_2.md`. Each must be touched by exactly one commit, and
  `RUNBOOK.sh` and `AMENDMENT_1.md` must stay unchanged. The tooling files and `PLAN.md` must remain byte-identical
  to the plan commit, and the executed file must be the committed `RUNBOOK_2.sh`.

No run, option, date, temperature, pass count or comparison changes.

**Why the excluded files are not needed to recount the outcomes.**
- Every outcome of `PLAN.md` section 4 is computed from what stays on the branch:
  - the predictions (`V5/prediction.json`, the seals);
  - the run records (`noisy_record.json`, `readonly_record.json`);
  - the per-run analyses;
  - the step statuses.
- The inverter gate's verdict and its measured quantities are kept in `inv/inverter_gate.json`,
  `inv/n0/runs/<seed>/MEASURE.json`, the Lean gate files and `inv/K3_BUDGET.json`.
- `MEASURE.json` records the sha256 of each excluded `input.spice`, `trace.txt` and `ngspice.log`, run by run.
- The two files of `inv/network_op/` (the deck of the fingerprint operating point, and its log) have no such
  record. Their content is the network deck (kept as `deck.spice`, whose sha256 `inverter_gate.json` records) and the
  fingerprint kept in `inv/NETWORK_FINGERPRINT.json`.
- What is lost is the possibility to re-derive the inverter measures from the raw voltages, as with the
  `trace.raw` files of `AMENDMENT_1.md` section 8.

**Measured sizes** (pilot instance NOT1_47121, the files the records commit would carry):

| Unit | RUNBOOK.sh | RUNBOOK_2.sh |
|---|---|---|
| 27 °C controls (stage D, N0, transfer reference, mismatch decks) | 6.1 MB | 0.9 MB |
| one stage D with its N0 (arm A, one temperature) | 5.5 MB | about 0.3 MB |
| B and C at one temperature (probe and four runs) | 0.4 MB | 0.4 MB |
| one NOT1 instance (controls, A at 7 T, B/C at 7 T) | about 48 MB | about 7 MB |

The XOR3 and ANDOR3 figures are estimates from the v6 published results (XOR3_10738, ANDOR3_19605), not
measurements:
- **XOR3,** which has two inverters, carries about 12 MB of inverter files per stage D (9.8 MB of them traces), and
  each instance runs 4 stage Ds. That is about 72 MB per instance with `RUNBOOK.sh` and about 24 MB with
  `RUNBOOK_2.sh`.
- **ANDOR3** has no inverter, so nothing is excluded: about 23 MB per instance, mostly session logs and decks.
- **The whole study** comes to about 2.6 GB with `RUNBOOK.sh` and about 0.6 GB with `RUNBOOK_2.sh`.

## 3. Staged launch, refined

This replaces `AMENDMENT_1.md` section 4.
1. W01, W07 and W11 run `RUNBOOK_2.sh … --controls-only` on their first instance.
2. Once all three pass, W11 runs its first instance (NOT1_10200) completely: all arms, the records push and the
   trace rule.
3. W11's evidence branch is inspected before any other worker starts its arms.
4. If a runbook defect shows there, that instance's runs stay as they are, flagged, and are never rerun. The defect
   is handled by a further amendment before the other workers start.

## 4. The final analysis enumerates the expected cells

The final analysis does not take its denominators from the files present. `SUMMARY_<INST>.json` and its
`eligibility_at_T` concatenate what exists.

The analysis first lists every expected cell from `PLAN.md` section 3 and the layout of `AMENDMENT_1.md` section 3:
- arm A at each of its temperatures;
- arms B and C at each grid temperature, in both variants;
- for each of the 54 instances.

It then classifies each cell from the records. A missing file is "not completed".

## 5. B and C at one temperature share their probe

At one temperature, the four B/C runs of an instance (B and C, variants (i) and (ii)) start from presets corrected by
the same read-only probe:
- **A failed probe** removes all four runs at that temperature: they are "not completed", and the reason given is
  the probe.
- **A cut B/C step** (`BC_T<T>`, which holds the probe and the four runs) falls under the cut rule of
  `AMENDMENT_1.md` section 6 as one step. If restarted, all five runs rerun.

`PLAN.md` section 4's "a failure of variant (i) does not remove variant (ii)" holds, except through this common probe.
