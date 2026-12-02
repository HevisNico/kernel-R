# Step 2, amendment 1: local paths in three kinds of side files

Written before any step-2 network run, after worker W10's stage D. It changes no measurement, no seal and no
comparison.

## The defect
`step2 stage_d` passes absolute paths to the frozen tools. Unlike the pilot, which used relative paths, three kinds of
side files then hold a local absolute path:
- `D/kernel/MANIFEST.json` and `D/kernel/LEANCELL.json`, field `prediction`, written by leancell through stage_d6;
- `seal.log`: "sealed … in <path>/seal".

The staged-content gate refused them at W10's first commit (C1). Nothing was pushed.

The sealed files do not embed these paths:
- the seal (`seal/<TAG>_<SEED>.json`, MANIFEST.json, SHA256SUMS), V5/prediction.json and D/prediction.json hold no
  path (checked on the pilot's files);
- the prediction's `kernel` section is deterministic: no path, no time (stage_d6.py);
- the seal sha256 and the reproduction check are therefore unaffected.

## The fix
A new subcommand, `trimsim.py step2 redact Wnn`, applies the pilot's rule to every file under each of the worker's
`step2/<instance>/` folders (and `step2/controls/` on W10) that holds a local path and is not ignored by git:
- a copy `<stem>.redacted<suffix>`, with each local path replaced by `<redacted local path>`;
- the original's sha256 in `<name>.sha256`;
- the original's exact name in that folder's `.gitignore`, and the original out of the index.

The original stays on the worker's disk. A sealed or measured file holding a local path is never redacted: `redact`
refuses (exit 1) and the worker stops and reports. Those files are seal/, V5/prediction.json, D/prediction.json,
D/record.json, TRIMS.json and REPRO.json.

`prepare`'s procedure check also covers this file. Workers fast-forward their branch to the amended plan commit before
running anything else, so the check passes on the amended files.

## Worker sequence after this amendment (PLAN.md §7)
- Before each commit (C1 and C2), run `step2 redact Wnn`, then `git add` the instance folders again, then
  `step2 gate`.
- Finished stage D results stay valid and are not rerun.
