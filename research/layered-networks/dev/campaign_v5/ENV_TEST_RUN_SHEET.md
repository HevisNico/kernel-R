# Plan v5: run sheet for the environment test session (development only)

For the fresh test session on the "kernel-R campaign" environment, with nothing else running on it. Each step gives the exact command, its inputs and the expected output. Run the steps in order. Stop at the first step whose output differs from what is expected, and report it as it is. Do not work around it.

All paths are relative to the repository root. `LN` = research/layered-networks, `W` = a scratch work folder outside the repository (for example `$HOME/v5test`). No file is committed and nothing is pushed from this session.

## 0. The code

- **What is checked out.** The branch dev/campaign-v5 at the commit named when the sheet is handed over, fetched by name, in a clean clone.
  - **Prerequisite, not met yet:** that branch is local to the development session. It must first be published, which needs a push approval of the exact sha, or handed over as a git bundle.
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
  - W/chain3/replay.raw, with its Date line replaced by the published one ("Date: …" of the published run), has sha256 f7ae92bc901204a5f78ca15aaae367c74af2e0b34bcf6b67d869300337c09949 (LN/dev/rehearsal1/replay/runs/RAW_SHA256SUMS.txt).

## 4. The unit suites (no simulation)

```
cd LN && for t in test_arrival_bound test_eligibility_v5 test_report_v5 test_launch_v5 test_analysis_v5; do python3 -B tests/$t.py | tail -1; done
```

- **Expected:** "10 tests passed", "12 tests passed", "4 tests passed", "9 tests passed", "2 tests passed".
  - test_launch_v5 includes a bounded probe of 1 GB in a temporary folder, deleted afterwards.

## 5. The byte-identity diff (§3.3)

```
python3 -B LN/dev/campaign_v5/identity_diff.py W/identity K02
```

- **What it runs:**
  - `campaign.py run test` and `launch_v5.py run test` on the same test template and plan_split3's plan K02 (NOT1_6213), each against its own local bare seal remote;
  - then every file of the two roots is compared.
  - It takes about the time of one NOT1 instance with its noisy rounds, twice.
- **Expected:**
  - exit 0, with summary `unexpected: 0`, `semantic: 0` and `runs_ok: true`;
  - W/identity/IDENTITY_DIFF.json lists every differing file with its reason.
- **Report:** IDENTITY_DIFF.json in full, and any UNEXPECTED or SEMANTIC line as it is.

## 6. End-to-end tests of §8 and §10, which need a real run

Each test uses the same Work helpers (tests/test_campaign.py) and launch_v5.py in test mode. They are to be written as tests/test_launch_v5_e2e.py and are not yet written. The sheet lists what each must show:

| Test | How | Expected |
|---|---|---|
| refusals | each row of LAUNCHER_DESIGN.md §3.1, through `launch_v5.py launch` | the row's message, and nothing started |
| N0 fails, the noisy rounds still run | a test template whose N0 limit kills one designated instance's N0 | its N1–N3 start after the machine's other D/N0 steps are final |
| a third XOR3 waits | a plan with 3 XOR3 instances | never more than 2 XOR3 chains running (RUNS_TABLE.tsv times) |
| the duplicate does not block | a K03 duplicate whose home seal comes late | the noisy rounds of K03's own instances start before the duplicate's N0 |
| interruption and resume | SIGTERM to the runner during D | D "interrupted", never rerun; RESULT lost = 1 |
| container change | change what `uptime -s` returns (a stub on PATH) between two steps | CONTAINER_CHANGED.json; nothing more starts; resume reruns CHECKS first |
| disk | a test template whose guard is just below the free space after N0 | noisy rounds deferred with their cause, N0 not held |
| seal not public | a seal remote that accepts the push and then loses the commit (a stub remote) | N0 "refused: seal not public" |

## 7. What to send back

- ALLOWANCE.json, plus df after the deletion.
- The envcheck output.
- The chain check's two sha256.
- The suite tails.
- IDENTITY_DIFF.json.
- The commit checked out.
- `uptime -s` at the start and at the end.
