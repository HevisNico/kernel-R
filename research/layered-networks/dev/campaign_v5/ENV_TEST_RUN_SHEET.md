# Plan v5: run sheet for the environment test session (development only)

For the fresh test session on the "kernel-R campaign" environment, with nothing else running on it. Each step gives the exact command, its inputs and the expected output. Run the steps in order. Stop at the first step whose output differs from what is expected, and report it as it is. Do not work around it.

All paths are relative to the repository root. `LN` = research/layered-networks, `W` = a scratch work folder outside the repository (for example `$HOME/v5test`). No file is committed and nothing is pushed from this session.

## 0. The code

- **What is checked out.** The branch research/campaign-v5-dev at the commit named when the sheet is handed over, fetched by name, in a clean clone.
  - **Prerequisite:** the named commit must be on that remote branch. It is pushed only after an approval of its exact sha, as a fast-forward; otherwise it is handed over as a git bundle.
- **Check:** `git rev-parse HEAD` must equal the named commit, and `git status --porcelain` must be empty.
- **The pinned environment:**
  - ngspice, the PDK at research/circuit/pdk, Lean 4.35.0;
  - the kit and noise worktrees at campaign_template.json's kit_commit and noise_commit;
  - Python 3.13 with numpy 2.3.5.

## 1. The writable space, a bounded proof: after the install, BEFORE envcheck (§11.4)

```
python3 -B LN/launch_v5.py probe-allowance W/probe 45 --env-test-session
```

- **Expected:**
  - exit 0;
  - W/probe/ALLOWANCE.json, with start, end, bytes_written = 45 000 000 000, `stopped_by` "cap reached", proven_writable_gb 45.0, df_before, df_after_delete, and the statement "at least 45.000 GB writable, proven at <time>";
  - W/probe/allowance_probe/ is gone afterwards.
- Then record `df -h W` after the deletion.
- An exit 1 (stopped early by ENOSPC) is reported as it is: the space is then smaller than 45 GB.
- Report ALLOWANCE.json in full. Its proven_writable_gb is the value that goes into the freeze.

## 2. Envcheck

```
cd LN && python3 -B envcheck_layered4.py check
```

- **Expected:** every check ok (exit 0).

## 3. The chain check, XOR3_88529 case 3

- **Input:** the published instance folder out_K01/XOR3_88529, fetched by name, read-only, from evidence/combined-rehearsal-K01, into W/inst/XOR3_88529. That needs its D/record.json and D/input.spice, as replay.py reads them.

```
python3 -B LN/dev/rehearsal1/replay/replay.py . W/inst/XOR3_88529 3 W/chain3
sha256sum W/chain3/replay.json
```

- **Expected:**
  - replay.json sha256 = 468b166c4309fb25c2785daa1cff16178869227d0e34365491e9e37055aeead2;
  - W/chain3/replay.raw, with its Date line replaced by the published one, "Date: Fri Nov 27 18:48:45  2026" (two spaces before the year), has sha256 f7ae92bc901204a5f78ca15aaae367c74af2e0b34bcf6b67d869300337c09949 (LN/dev/rehearsal1/replay/runs/RAW_SHA256SUMS.txt).
- **Then the reference rule** (CHAIN_CHECK_REFERENCE.json): the raw without its single "Date:" line, that line and its newline only. The raw has no final newline.

```
python3 -B LN/launch_v5.py raw-sha256-without-date W/chain3/replay.raw
```

  - **Expected:** `f308736c97528434c58226645117534c3377c4d4e07a7230aadbe3a4c6ad086d  16170817`. It refuses unless the raw has exactly one such line.
  - The same comparison is what `launch_v5.py launch` makes in its blocking chain check (chaincheck=DIR).

## 4. The unit suites (no simulation)

```
cd LN && for t in test_arrival_bound test_eligibility_v5 test_report_v5 test_launch_v5 test_analysis_v5 test_work_tree test_identity_diff test_k3_v5 test_seal_defect_grid_v5; do python3 -B tests/$t.py | tail -1; done
```

- **Expected:** "10 tests passed", "12 tests passed", "10 tests passed", "21 tests passed", "17 tests passed", "5 tests passed", "4 tests passed" (test_identity_diff), "9 tests passed" (test_k3_v5), "80 single-instance cases and one group of 7 run; departures from the rule: 0".
  - test_launch_v5 includes a bounded probe of 1 GB in a temporary folder, deleted afterwards, and four runs of the real scheduling loop (Runner.schedule) with stub jobs.

Then the independent cases, from research/campaign-v5-tests fetched by name into W/cases (read-only):

```
cd LN && python3 -B tests/v5_cases_adapter.py W/cases/research/layered-networks/tests/v5_cases W/cases_result.json | tail -1
```

- **Expected:** "99 of 99 cases pass" at research/campaign-v5-tests 4117af7d.

## 5. The identity diff between the two launchers (§3.3)

This step is separate from §6: run and report it on its own. §6 does not wait for its result, and its result does not change §6's.

```
python3 -B LN/dev/campaign_v5/identity_diff.py W/identity K02
```

- **What it runs:**
  - `campaign.py run test` and `launch_v5.py run test` on the same test template and plan_split3's plan K02 (NOT1_6213), each against its own local bare seal remote;
  - then the two roots are compared.
  - It takes about the time of one NOT1 instance with its noisy rounds, twice.
- **Compare only**, on two existing roots, no simulation (run 3's roots first):

```
python3 -B LN/dev/campaign_v5/identity_diff.py compare W/identity/root_A_campaign W/identity/root_B_launch_v5 W/identity/COMPARE.json
```

- **Blocking: the scientific equalities S0–S10 only** (identity_diff.py's docstring):
  - the same instances, at least one;
  - byte identity of deck.spice, N*/input.spice, the inverter trace.txt files, the .olean files and the prediction's Lean file;
  - record_core equal;
  - D/prediction.json equal except /env_sha256 and /inverter_gate/source/sha256;
  - B's seal = V5 byte for byte, and V5 = D except /v5 and the three /code entries;
  - inverter_gate.json equal except /deck, the times and measure_sha256;
  - MEASURE.json equal except the machine times and the log hashes;
  - noisy_record.json equal except seal_log and cost;
  - trace.digest.json equal except /date_line;
  - the comparisons' verdict, differences and compared equal;
  - the same steps (v5 apart) and the same statuses.
- **Not blocking: the list.** The tool lists every other difference by pointer, with no rule:
  - every file on one side only;
  - every JSON file that differs, pointer by pointer, with both values;
  - every other file that differs, as a line diff: the logs without their "Reference value" lines, a binary file as "binary, differs".
  - It includes N*/extract/*, KERNEL_BUILD.json, the whole status.json, the logs, and A's /controls/U, printed in full.
  - The list is read once and signed. It does not change the exit code.
- **Expected:** exit 0. The output prints each of S0–S10 with "ok", then the line `BLOCKING ok  listed …`.
- **Limits of this test**, stated:
  - identity is shown between the two launchers on one NOT1 instance only;
  - no launcher is run twice on the same plan, so no run is repeated;
  - each listed difference is accepted for its nature (a time, a path, a per-driver seal commit, a v5 field), not by a measure of how much it varies;
  - the XOR3 path is covered by E5 and E14, not by this test;
  - the U control and the room_K3-false case are not exercised.
- **Report:** IDENTITY_DIFF.json (or COMPARE.json) in full, and every FAILED line as it is.

## 6. End-to-end tests, which need a real run (tests/test_launch_v5_e2e.py)

```
cd LN && E2E_CHAINCHECK_DIR=W/inst/XOR3_88529 python3 -B tests/test_launch_v5_e2e.py W/e2e
```

- It runs the cases below in order and writes W/e2e/TEST_E2E.json. `--list` prints them. Report TEST_E2E.json in full.
- For every case, the summary gives executed yes/no and passed yes/no separately, and the totals. A case not executed (skipped or not selected) reads "passed: no", with its reason.
- Without ngspice, Lean 4.35.0 or the PDK it prints SKIPPED and exits 0; that is not a pass.

Each test uses the Work helpers of tests/test_campaign.py (a tree, a local bare seal remote, a test template, plan_split3's plans) and runs `launch_v5.py` in TEST mode. Every test also checks three things:
- JOBS.json gives every job a final status, with a non-empty cause unless it is "done";
- RESULT.json's noisy_not_run and stopped_for_disk agree with JOBS.json;
- no file outside OUTROOT changed.

| # | Test | How | Expected |
|---|---|---|---|
| E1 | refusals | each row of LAUNCHER_DESIGN.md §3.1, through `launch_v5.py launch` | the row's message, exit 1, nothing started (no status.json) |
| E2 | the start refusal on disk | allowance=FILE whose proven_writable_gb < estimated peak + guard | "refused: estimated peak … exceeds the proven writable …", nothing started |
| E3 | N0 first, then the noisy rounds | the home plan K01 (NOT1_6212, with U) | in RUNS_TABLE.tsv, the first N1 starts after the last own N0/C0 ends |
| E4 | a failed N0 still gets N1–N3 | a test template whose N0 limit kills one designated instance's N0 | that N0 "timeout"; its N1–N3 run after the other chains are final |
| E5 | at most 2 XOR3 in flight | a plan with 3 XOR3 instances | from RUNS_TABLE.tsv times, never more than 2 XOR3 instances between their first chain step's start and their last noisy round's end, counting the gaps between chain steps |
| E6 | the duplicate first, never blocking | host = K02 plus K03's duplicate, on 1 core; the home K01 starts once the host's first own noisy round has started | from the start times (JOURNAL.jsonl, seal_wait.json, seal_fetch.json): an own noisy round started before the seal was found, and none started between the seal being found and the duplicate's N0; if no noisy round was pending when the seal came, FAIL "not exercised" (rerun) |
| E7 | U after the chains, not blocking | a plan with U_groups | U starts after its group's chains are final, and the noisy rounds do not wait for it |
| E8 | the soft margin | one XOR3 instance, a test template whose guard is 1 GB below the free space at the start (NOT1's noisy raw, 0.034 GB, is a narrower window than its own chain's writes) | noisy rounds "deferred for disk … below the soft margin …"; N0 not held |
| E9 | the floor | free space below the guard from the start (a guard larger than the free space) | every N0 "held_for_disk … below the floor …", every noisy round deferred with its cause, nothing started, nothing deleted |
| E10 | interruption and resume | SIGTERM to the runner during D, then `resume` | D "interrupted", never rerun; its later parts "not run"; RESULT lost = 1 |
| E11 | container change, then resume | `launch` in test mode with LAUNCH_V5_TEST_BOOT_ID_FILE (a file standing in for the boot_id), changed after the deck, and a stub `uptime` on PATH that alternates at every call; then `resume` twice | CONTAINER_CHANGED.json, nothing more starts, pending jobs "not run" with that cause; resume with a chaincheck= folder that cannot replay is REFUSED (one more CHECKS.json entry, no step started); resume with chaincheck=E2E_CHAINCHECK_DIR passes the chain check, and that CHECKS.json entry precedes the first resumed step |
| E12 | seal not public | a seal remote that accepts the push and then loses the commit (a stub remote) | N0 "refused: seal not public … (after 4 attempts)"; the instance's noisy rounds are designated and not run, with that cause. Each seal check makes 4 attempts with 105 s of waits, so E12 takes about 7 minutes more |
| E13 | the probe's refusals | `probe-allowance` without --env-test-session, and while an ngspice process runs | refused, nothing written |
| E14 | the analysis on a launch_v5 root | XOR3_46230 and XOR3_88529, one noisy round; then forged copies (test_campaign.reseal) | clean: 46230 held, 88529 not_eligible_v5, no seal defect; a byte of V5/prediction.json or a field of the sealed v5 part: a seal defect of 46230; K09, a stop by own check with every arrival in range: refuted_stopped_by_own_check and the group refuted in RESULTS.json; K10, the same with one arrival out of range: premise_violated, flagged in NOTICE, published first; K11, a crash: not_completed |
| E15 | two working directories | identity_diff (its blocking part, S0–S10) and E1, from the repository root and from inside LN | both pass from both |

## 7. What to send back

- ALLOWANCE.json, plus df after the deletion.
- The envcheck output.
- The chain check's two sha256.
- The suite tails.
- IDENTITY_DIFF.json.
- The commit checked out.
- The container's identity (`cat /proc/sys/kernel/random/boot_id`) at the start and at the end, and `uptime -s` for information.
