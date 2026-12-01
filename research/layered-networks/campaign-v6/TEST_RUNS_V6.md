# Campaign v6: the test runs before the freeze

The runs on the environment with ngspice 42, Lean 4.35.0 and SKY130 at `1232782c`, from checkouts of
`research/campaign-v6-dev` (paths below are relative to `research/layered-networks/` unless stated). Nothing here
pushed to GitHub: every pass used local bare repositories standing for it. Kit `d599300d`, noise `458bc7a6`.

## 0. Setting up a fresh container

Five steps each fresh container needed:

1. The environment's Python virtual environment (`layered-venv`: Python 3.13, numpy 2.3.5) first on `PATH`.
2. `research/circuit/pdk` linked in the checkout and in both worktrees, the kit's and the noise tree's. Without the
   kit's link, `test_campaign_run17` fails within seconds.
3. A non-shallow clone (`c5c06e00` must be reachable).
4. `git fetch origin research/campaign-v5-dev`, so that `b68fcccc` is present for `tests/test_from_v5.py`.
5. 40 GB free at launch.

How to launch:

- No wrapper or watcher whose command line names the OUTROOT may run beside the driver: `campaign.py` refuses to
  start while such a process exists (two first launches of the final pass were refused this way, with nothing
  created).
- A watcher must not match its own command line or the OUTROOT.
- Launch with the exact command, under `setsid nohup`, with its log outside the work folder.

Then the checks: `python -B envcheck_layered4.py check`; clean worktrees at the kit and noise commits
(`git worktree add --detach <KIT> d599300d51fcf3a1a4c33d103b89827f8ac4da41`,
`git worktree add --detach <NOISE> 458bc7a6d763127ff2fe0214e2cb79a1a6549f9b`); the whole suite.

## 1. The suite and the analysis on the twelve rehearsal-1 roots (one machine, at `b058c695`)

- `python -B tests/run_suite.py --all`: "38 of 38 test files pass" (`test_campaign_run17` 1 650 s).
- `python -B tests/e2e_analysis_v6.py <ROOTS> <WORK>` on the evidence branches `evidence/combined-rehearsal-K01` …
  `K12`, with the real regeneration (`from_v5.regenerate_v5`): `E2E PASS`, 17 of 17 regenerations byte-identical,
  problems `[]`. `E2E_ANALYSIS_V6.json` SHA-256 `d06aedb1c1c6490eec1e9aa617002faaf6c3c6e32e9ba4d8978528978d4c98ae`.
- The per-machine "order" check is false on all 12 roots, as expected for rehearsal-1 roots: old chain, one seal per
  instance, no v6 record commit.
- This is the only run that exercises the analysis over many machines' records (§3, the limit).

## 2. The earlier passes

- **First pass**, K01 and K06 at `2ebef820`. It found three defects: the failed stage D record, the record commit
  that dropped its base's files, and U's extract. They were fixed in `080816e3`, `3a3e5ba1`, `87b45c05` and
  `9f3faa27`.
- **K01 rerun** at `9f3faa27`, on the same draw (bundle on `evidence/devtest-v6-draw`, `aaafa8b5`). XOR3_61584's
  stage D failed again (24 s), now with the simulator's message as its cause and its 13 D files hashed. The record
  commit `5270283d` is additive. Stopped at 10:12:07Z by decision.
- **K07** at `9f3faa27`. ANDOR3_58568's stage D was done (2 722.7 s) and eligible. The record commit `c2231195` is
  additive. Stopped at 10:16:22Z; one N0 was then labelled "failed, exit -9" (§4).

## 3. The final pass

Code `b058c6950cc64be3e444ff252e6c06727517ebd8` on all three machines (`1f8ae9dd` after it is text only), three
machines of the 15-machine split, each with its own local remote.

- Set-up, deterministic: `GIT_AUTHOR_DATE=… GIT_COMMITTER_DATE=… python -B tests/devpass_v6.py <WORK>
  machines=K06,K12,K13 extra_excluded=<FILE>`, FILE being the 8 first-pass and the 4 K07 seeds (§5), SHA-256
  `80eed80a4cfba7beda65fcc123a89b3715d0a9118c2e70769b74664b1b989779`. The same on the three machines: freeze stand-in
  `af1fbb38626b4aa73974d42b43838a036f6595b5`, draw `1ca8f7638537f4b024ca1479a9097a9627f7a514`.
- Per machine: `python -B campaign.py run test …`; then `python -B campaign.py u test … machines=Knn`; then
  `python -B analysis_v6.py test … times=bare machines=Knn`.

**K06**: NOT1 85055, XOR3 63494 and 40567; D4 on 85055 and 40567.
- Run 09:38:10Z → DONE 14:48:46Z, exit 0. Incidents `[]`, job errors `[]`, stopped for disk `[]`. Chain check ok at
  both starts. Peak disk 29.4 GB used.
- U (`machines=K06`): NOT1 85055 held, XOR3 63494 held, ANDOR3 "no eligible U". U's raw traces kept, their SHA-256
  equal to the published `raw_retained_sha256`.
- Analysis rc 0, `RESULTS.json` SHA-256 `755dd212f1016c59edd92917e82fed97b985e790871a79d14da6149c8ae5fe22`. Global and
  per-machine checks all ok (files, instances, one record, order, regeneration 3/3, results append).
- NOT1_85055 K0 held, K3 held; XOR3_63494 K0 held, K3 no room; XOR3_40567 observed (not eligible). S held. D4: NOT1
  and XOR3 do not exceed. Every commit additive.

**K12**: ANDOR3 45690, XOR3 42546 and 64786; D4 on 45690 and 64786.
- Relaunched 09:39:47Z → DONE 14:45:36Z. Incidents `[]`, job errors `[]`, stopped for disk `[]`.
- U (`machines=K12`): ANDOR3 45690 held, XOR3 42546 held, NOT1 "no eligible U".
- Analysis rc 0; global and per-machine checks all ok.
- ANDOR3_45690 K0 held, K3 no room; XOR3_42546 K0 held, K3 no room; XOR3_64786 K0 held, K3 held. Letters F only
  12/12, coverage 12/12. S held. D4: ANDOR3 and XOR3 do not exceed. Every commit additive.
- Each results commit holds one file more than `results_log.json`'s count: its own `publications/<kind>.json`
  manifest, by design.

**K13**: XOR3 29423, 50478 and 94813; the zero-noise case 29423.
- Relaunched 10:20:03Z → DONE 15:07:01Z. Incidents `[]`, job errors `[]`, stopped for disk `[]`.
- **Zero-noise identity: "verified"**. The decks are equal outside the noise lines; words, lessons, tests and skews
  are equal; 24 and 24 slots, 0 emissions differ; of 192 u values, 2 differ by 1 in the last digit (1e-7 V), none by
  more.
- U (`machines=K13`): XOR3 29423 held; raw trace kept (18 146 954 bytes, SHA-256 `bd305693…12be`, equal to the
  published hash).
- Analysis rc 0; global and per-machine checks all ok. The three XOR3 K0 held, K3 no room. S held. Every commit
  additive.

On each machine, rehearsal 2's outcome reads "not conclusive", as expected: one machine cannot reach the floors.

**Limit.** Each machine was analysed alone (`machines=Knn`). The analysis over many machines' records is exercised
only by the twelve rehearsal-1 roots (§1).

## 4. Known behaviour

- An N0 killed at a driver stop may be labelled "failed, exit -9" instead of "interrupted"; both count "not
  completed".

## 5. Development seeds

Every seed below was simulated before the freeze. All join rehearsal 2's exclusion list, each with its noise seeds
10 S + 0..3:

- first pass: 27574 31575 41367 49255 61584 63844 66881 82286;
- K07: 58568 34206 69547 85889;
- final pass: 29423 40567 42546 45690 50478 63494 64786 85055 94813.

## 6. The freeze commit

The freeze commit is the tested code commit, `b058c695`, plus only commits that touch this file, or the text's
wording without changing a rule. Each is listed here with its diff:

- `1f8ae9dd`, `campaign-v6/PREDICTION.md`, A.14, one line: "for a failed stage D, the simulator's own status line" →
  "for a failed stage D, the simulator's own status message" (the code records the simulator's whole fatal message).
- The commit that adds these results: `campaign-v6/TEST_RUNS_V6.md` only.
- The freeze commit, which:
  - sets `FROZEN_TEMPLATE_SHA256` in `campaign.py` to the SHA-256 of `campaign_template_v6.json` (unchanged);
  - regenerates `FREEZE_PINS.json` with `pins_v6.py` (new), after that constant is set;
  - adds the rehearsal-2 exclusion list `campaign-v6/EXCLUDED_REHEARSAL2.json`, built and checked by
    `excluded_v6.py` (new): the register, rehearsal 1, the yield lot, XOR steps 2 and 3, and §5's seeds, each with
    10 S + 0..3;
  - adds `campaign-v6/FREEZE_V6.json`, with the text's SHA-256;
  - changes the wording of A.15: "U as the final step, from the published records, with no time limit" → "… with no
    waiting deadline" (the run keeps its time limit);
  - changes the template test of `tests/test_launcher_v6.py` to the frozen state: campaign mode accepts the template,
    test mode refuses it.

  It is checked before any push by `campaign.py check campaign …` and by `pins_check`.
