# v5 cases: the adapter contract

The cases in this directory are black-box data. They were written from the v5 specification (sections A to I) without
seeing the implementation. The implementer writes ONE adapter that, for each case file, takes `input`, calls the
implementation, and returns an object that the generic matcher below compares with `expected`.

## 1. The case file

Every `*.json` file in this directory (all except this file and CASES.md) is one case:

| Field | Meaning |
|---|---|
| `id` | the case name; it equals the file name without `.json` |
| `suite` | one of `instance`, `grid`, `letter`, `noise`, `launch`, `disk`, `seed_move`, `duplicate` |
| `spec` | the specification sections the case exercises (`"A"` ... `"I"`) |
| `description` | one line, with the arithmetic |
| `interpretation` | `null`, or the reading of the spec this case relies on where the spec text leaves room. A case with an interpretation tests that reading, which a later decision may overrule |
| `input` | the adapter's input, below |
| `expected` | the asserted output, below |

## 2. Matching rules (the same for every suite)

- `expected` is PARTIAL: only the keys it lists are checked. The adapter may return more.
- Dicts are compared key by key, recursively.
- Numbers: integers must be equal. A float in `expected`, or any number compared with a float the adapter returns, is
  equal within an absolute 1e-6. Times are ns (integers where exact); separations are µs; L is ns and may be a float.
- Lists are ordered and compared element by element, EXCEPT these keys, which are sets (order ignored, no duplicates):
  `reasons`, `designated.*`, `must_start`, `must_not_start`, `start`, `deferred`, `triggered`, `mismatch`,
  `publish_before_first_run`, and `range.*` (the adapter must return each range sorted ascending; it is compared as a
  sorted list).
- Special keys:
  - `reasons_include: [...]`: every listed code is in the returned `reasons`. Other codes may be present.
  - `reasons: []`: the returned `reasons` is exactly empty.
  - `flags_include: [...]`: every listed flag is in the returned `flags`.
  - `mismatch_include: [...]`: every listed field is in the returned `mismatch`.
  - `cause_nonempty: true`: the returned `cause` is a non-empty string.
  - `null` in `expected` means the adapter returns `null` (JSON null / Python None), not "absent".

## 3. Suite `instance` (sections A, B, C, D)

One XOR3 instance, from its stage-D record and its inverter gate, plus (optionally) the observed N0 arrivals.

**Input**

| Field | Content |
|---|---|
| `tag`, `seed` | `"XOR3"`, an int |
| `record` | a fragment in the D/record.json format: `words` (`"1/0/0"` is c1_0's word, `"1/1/0"` c1_1's), `cells`, `inverters`, `lessons`, `tests`, and `slots`. Each slot has `kind` (`lesson`, `test`, `scan`), `T` (ns) and `reads`; a read has `layer`, `index`, `start`, `arrivals` (two entries, each int or null), `latch`, `emission`, `second`. Absolute times in ns |
| `inverter_gate` | a fragment in the inverter_gate.json format: `K0` (the instance's eligible_K0) and `inverters.n0` / `inverters.n1`, each with `measures.K0.emit` as a rational string `"p/q"` |
| `observed_N0` (optional) | `words`: the observed word per key; `arrivals.c1_0` / `arrivals.c1_1`: lists of `{read, direct, inverter}`, arrival dates RELATIVE to the slot T in ns, for the direct port and the inverter port of that cell |

**Output**

| Field | Content |
|---|---|
| `eligible` | bool: the XOR3 eligibility (eligible_K0 AND clause c1_0 AND clause c1_1 AND timing bound, and no abstention) |
| `reasons` | list of codes, empty when eligible: `eligible_K0_false`; `c1_0:<cell code>` and `c1_1:<cell code>`; `timing_bound`; `abstention` |
| `flags` | list; must contain `ABNORMAL_WORD` when either cell has an abnormal word |
| `cells.c1_0`, `cells.c1_1` | `measurable` (bool), `clause` (bool), `reasons` (cell codes: `off_schedule`, `emission_latch_mismatch`, `no_two_port_F`, `abnormal_word`, `margin_below_1580`), `flags` (`ABNORMAL_WORD`), and the three published numbers `first_F_margin` (first lesson F read in slot order), `lesson_min` (minimum over lesson F reads), `overall_min` (minimum over lesson and test F reads); ints in ns, `null` when there is no such F read |
| `timing` | `L.n0`, `L.n1` (unrounded, ns), `bound_ok` (bool), `range.c1_0` / `range.c1_1` (the sealed inverter-port range, sorted list of 1 or 2 arrival_rel values, ns relative to T), `sep_us.c1_0` / `sep_us.c1_1` (the separations, same order as the range, µs) |
| `announced` | only asserted when eligible: the announced word per key, at least `"1/0/0"` and `"1/1/0"` |
| `outcome` | only when `observed_N0` is given: `status` (`held`, `refuted`, `premise_violated_not_counted`), `counted` (bool), `held` (bool), and on a premise violation `violation` = `{cell, read, port ("direct" or "inverter"), observed_rel_ns}` (the FIRST violation, scanning c1_0 then c1_1, reads in order, direct port before inverter port), `observed_words`, `announced_words` |

The cases ask the timing fields of an instance that fails the timing bound only for `L` and `bound_ok`.

## 4. Suite `grid` (section B)

Input `{x_ns}` (int or float). Output `{arrival_rel_ns}` = 400 × ceil((x + 2400) / 400), an int.

## 5. Suite `letter` (section C, the frozen rule as a function)

Input `{m_ns, seps_us: [...]}`. Output:
- `per_sep`: one entry per separation, in input order: `{sep_us, e, letter}`, `letter` in `F`, `s`, `abstain`, or
  `uncovered` for a separation > 2.4 µs (then `e` is not asserted).
- `announced`: `F` if every separation gives F; `s` if every one gives s; otherwise `abstain`.

## 6. Suite `noise` (section E)

**Input**: `instances`: list of `{id, tag, seed, eligible (XOR3, frozen) or eligible_K0 (NOT1, ANDOR3), sealed_words,
sealed_ranges}`; `rounds`: `N0`..`N3`, each a map id → `{status (finished, failed_to_start, failed_to_finish), cause,
words, arrivals, inverter_emit (optional, noisy measure)}`. `arrivals` has the instance-suite format.

**Output**:
- `designated.N1` / `.N2` / `.N3`: the ids designated by the seal (sets).
- `comparisons.<round>.<id>`: `held`, `refuted`, `premise_violated_not_counted`, or `not_compared` (the round did not
  finish).
- An instance whose `sealed_ranges` is empty (NOT1, ANDOR3) is compared on its words only.
- `official_verdict.<id>`: the verdict, from N0 (K0) only.
- `report.<round>`: `{designated, finished, compared}` instance counts, N0 included; `report_distinct_seeds.<round>`:
  the same counted over distinct seeds.
- `failed_rows`: list of `{round, id, status, cause}` for every round that failed to start or finish, ordered by round
  then id.

## 7. Suite `launch` (section F)

**Input**: `machine` (the machine deciding), `free_cores`, `jobs`: list of `{id, kind (deck, inv, D, N0, N1, N2, N3, dup),
tag, origin (the machine the instance belongs to), runs_on, status (pending, running, done, failed, ...), cause}`.

**Output**: `start`: the ordered list of job ids the machine starts now. Assertions:
- `must_start` / `must_not_start`: ids in / not in `start`.
- `start_count`: the length of `start`.
- `before: [[a, b], ...]`: if b is in `start`, then a is in `start` too, no later than b (a has priority for cores). A pair whose b is not started asserts nothing.
- `start_count_kind`: counts in `start` by kind; `noisy` counts N1, N2 and N3 together.
- `start_count_tag`: counts in `start` by tag.

## 8. Suite `disk` (section G)

**Input**: `allowance_gb` (the measured allowance), `estimated_peak_gb`, `free_gb`, `largest_noisy_raw_gb`,
`candidates`: list of `{id, kind}` with kind `N0`, `dup`, `N1`, `N2`, `N3`.

**Output**: `batch_refused` (bool), `start` (set of ids), `deferred` (set of ids), `held_for_disk`: list of
`{id, cause}` for the N0 candidates (own and duplicate) held below the floor, `deferred_for_disk`: list of `{id, cause}`
for the deferred noisy rounds; both lists follow the order of `candidates`; `deleted`: list of whatever the guard deleted (always asserted empty).

## 9. Suite `seed_move` (section H)

**Input**: `now_min`, `check_interval_min`, `machine_order` (the fixed order), `machines`: map name →
`{session_lost, progress, batch_finished, finished_at_min}`, `seeds`: list of `{seed, machine, chain_started: {deck,
inverters, D, N}, status_entries, moved_before}`.

**Output**: `is_check_time` (bool), `triggered` (set of machines whose trigger fires), `moves`: list of
`{seed, from, to}` ordered by seed, `publish_before_first_run`: the seeds whose move is published before their first
run (every moved seed must be in it).

## 10. Suite `duplicate` (section I)

**Input**: `seal_path`, `origin_log: {seal_sha256, commit}`, `history`: list of `{commit, parent, changes: {path:
sha256}}` oldest first, `fetch_tip` (the branch tip when the duplicate fetched), `fetched_seal_sha256`.

**Output**: `equal` (bool), `introduced_commit` (the commit that introduced `seal_path`), `mismatch`: the compared
fields that differ (`seal_sha256`, `commit`).

## 11. Additions J to N (second commit)

New matching keys, for these suites only:
- `excluded_include: [...]`: each listed dict appears in the returned `excluded` list (partial match per dict).
- `max_written_gb_at_most: x`: the returned `max_written_gb` is ≤ x.
- `observed_letters_present: true`: the entry carries the instance's observed letters (field `observed_letters`, non-null).
- In `premise_violated` (a list), each expected dict is matched partially against the returned entry at the same position.

### Suite `measures` (J, M, N)

**Input**: `instances`: the drawn XOR3 instances, each `{id, tag, machine, stage ("sealed" or "failed_before_seal"),
eligible (bool, null if never sealed), protocol_reads, sealed_letters, observed_letters, premise_violation (optional)}`.
- `protocol_reads` is the protocol's plan of reads, received or not: `{read, layer, cell, slot_kind (lesson, test,
  scan), ports (1 or 2)}`. The targeted reads are the rows with layer 1, cell c1_0 or c1_1, ports 2, and slot_kind
  lesson or test. Every instance also lists one-port tests, layer-2 reads and a scan read, which are not targeted.
- `sealed_letters`: read → `F` or `s` for every targeted read of a sealed eligible instance; null for an ineligible
  instance (full abstention) and for one that failed before its seal.
- `observed_letters`: read → the observed letter; a read missing from it is unverified; null when no trace arrived.

**Output**:
- `targeted_reads`: the total count.
- `issued`: `{all, F, s}`, the letters issued, sealed s letters included.
- `coverage`: `{numerator, denominator}`. The numerator is the targeted reads that received a prediction; the
  denominator is all targeted reads of all drawn instances.
- `no_prediction_causes`: `{abstention_by_rule, failure}`, in reads.
- `accuracy`: `{all, F, s}`, each `{correct, verified}`.
- `issued_unverified`: `{all, F, s}`.
- `networks`: `{with_prediction, all_abstention, agreeing, disagreeing, incompletely_verified}`.
  - The three categories partition `with_prediction`.
  - `all_abstention` counts the networks without any prediction, whatever the cause.
- `network_category`: id → `agreeing`, `disagreeing` or `incompletely_verified`.
- `networks_without_prediction_by_cause`: `{abstention_by_rule, failure}`.
- `premise_violated`: a list, one entry per premise-violated instance: `{id, cell, read, port, observed_rel_ns,
  observed_letters}`.

### Suite `verdict` (K)

**Input**: `instances`: `{id, tag, eligible_before_N, N0 (finished, stopped_by_check, failed_to_start,
failed_to_finish), N0_cause (text or null), premise_violated, comparison (held, refuted, or null)}`.
- `stopped_by_check`: the instance's own check stopped the run because of what the circuit did. This is a completed
  comparison, and the instance is refuted (its `comparison` is null in the input).
- `failed_to_start` and `failed_to_finish` (a simulator crash, a timeout) are not completed comparisons.

**Output**:
- `per_tag.<tag>`: `{counted, held, refuted, verdict}`.
  - An instance is counted only if it was eligible before N, its N0 completed (finished or stopped_by_check),
    and it was not premise-violated.
  - `verdict` is `refuted` if any counted instance is refuted. Otherwise it is `held` if counted ≥ the threshold
    (NOT1 30, ANDOR3 20, XOR3 20), and `below_threshold` if not.
- `excluded`: `{id, cause, detail}` with cause `not_eligible`, `N0_not_finished` or `premise_violated`; `detail`
  is the run's `N0_cause` for `N0_not_finished`.
- `published`: the ids of all instances in publication order, premise-violated instances first. The key
  `published_first: [...]` asserts that `published` starts with exactly these ids.

### Suite `probe` (L)

**Input**: `{cap_gb (number or null), test_session_flag, simulated_free_gb}`.

**Output**: `{refused, reason, max_written_gb}`. The reason for a missing flag is `no_test_session_flag`.
