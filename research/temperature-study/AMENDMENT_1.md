# Temperature study: amendment 1 (before any counted run)

**Status: development, not a preregistered campaign.** This amendment is committed with `RUNBOOK.sh` on
`research/temperature-study`, on top of the plan commit `c4b2c6d7`, before any counted run. It changes no tooling
file: every script of the plan commit stays byte-identical, and `RUNBOOK.sh` checks this before it runs anything.
`PLAN.md` is not edited; where this file and `PLAN.md` differ, this file applies.

## 1. Control 2 is not run on ANDOR3

The frozen `mmcheck.py` probes a fixed list of six transistors. Two of them belong to the front inverter
(`xn0.xmh1`, `xn0.xmj1`). ANDOR3 decks have no front inverter (their cells are `c1_0`, `c1_1`, `c2_0`, `c3_0` and they
have no inverter), so `mmcheck.py` stops on an assertion for every ANDOR3 instance. The tooling is not changed.
Control 2 is therefore **not run** on the 7 ANDOR3 instances. Each of them carries `"control2": "not run"` in its
records, and they are flagged in every table, as NOT1_47121 is.

## 2. An off-study diagnostic on one ANDOR3 deck

This was run once, outside the frozen tooling, and is not part of any count. It reuses `mmcheck.py`'s own probe
functions, with the device list replaced by six R-cell transistors.
- Instance: ANDOR3_19605, seed 19605.
- Decks: built by `stage_d6.py deck` at the C5 overlay, unwrapped at 27 °C and through `krwrap.py temp=T`
  elsewhere. Each deck differs from the 27 °C deck only in its one `.option temp=` line.
- Probe: as for every instance, ngspice 42 runs `setseed 19605`, `reset` and an operating point. It then prints
  `showmod` (vth0, u0, toxe) and the operating vth, which serves as a positive control.

**Result: the model parameters are identical at all eight temperatures, for all six devices. The operating vth
varies with T.** `showmod` prints 6 significant digits, so the comparison holds to 6 digits.

| Device | Parameter | −40 °C | −20 °C | 0 °C | 27 °C | 60 °C | 70 °C | 85 °C | 125 °C |
|---|---|---|---|---|---|---|---|---|---|
| xc1_0.x1.xmin | vth0 | 0.51297 | 0.51297 | 0.51297 | 0.51297 | 0.51297 | 0.51297 | 0.51297 | 0.51297 |
| xc1_0.x1.xmin | u0 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 |
| xc1_0.x1.xmin | toxe | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 | 4.14881e-09 |
| xc1_0.x1.xmin | vth (op) | 0.6979 | 0.6784 | 0.6588 | 0.6324 | 0.6001 | 0.5903 | 0.5756 | 0.5365 |
| xc1_0.x1.xmout | vth0 | 0.512851 | 0.512851 | 0.512851 | 0.512851 | 0.512851 | 0.512851 | 0.512851 | 0.512851 |
| xc1_0.x1.xmout | u0 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 |
| xc1_0.x1.xmout | toxe | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 | 4.14636e-09 |
| xc1_0.x1.xmout | vth (op) | 0.6955 | 0.6759 | 0.6563 | 0.6299 | 0.5975 | 0.5877 | 0.5730 | 0.5339 |
| xc1_1.x2.xmout | vth0 | 0.512967 | 0.512967 | 0.512967 | 0.512967 | 0.512967 | 0.512967 | 0.512967 | 0.512967 |
| xc1_1.x2.xmout | u0 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 |
| xc1_1.x2.xmout | toxe | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 | 4.14871e-09 |
| xc1_1.x2.xmout | vth (op) | 0.6960 | 0.6764 | 0.6568 | 0.6304 | 0.5980 | 0.5882 | 0.5736 | 0.5344 |
| xc2_0.x1.xmdis | vth0 | 0.443694 | 0.443694 | 0.443694 | 0.443694 | 0.443694 | 0.443694 | 0.443694 | 0.443694 |
| xc2_0.x1.xmdis | u0 | 0.0190619 | 0.0190619 | 0.0190619 | 0.0190619 | 0.0190619 | 0.0190619 | 0.0190619 | 0.0190619 |
| xc2_0.x1.xmdis | toxe | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 | 4.14928e-09 |
| xc2_0.x1.xmdis | vth (op) | 0.6912 | 0.6723 | 0.6535 | 0.6280 | 0.5969 | 0.5875 | 0.5733 | 0.5356 |
| xc3_0.x1.xmout | vth0 | 0.512547 | 0.512547 | 0.512547 | 0.512547 | 0.512547 | 0.512547 | 0.512547 | 0.512547 |
| xc3_0.x1.xmout | u0 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 | 0.0320988 |
| xc3_0.x1.xmout | toxe | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 | 4.14785e-09 |
| xc3_0.x1.xmout | vth (op) | 0.6952 | 0.6756 | 0.6560 | 0.6295 | 0.5972 | 0.5874 | 0.5727 | 0.5335 |
| xc3_0.xcmpm.xm1 (pfet lvt) | vth0 | −0.420408 | −0.420408 | −0.420408 | −0.420408 | −0.420408 | −0.420408 | −0.420408 | −0.420408 |
| xc3_0.xcmpm.xm1 (pfet lvt) | u0 | 0.00232025 | 0.00232025 | 0.00232025 | 0.00232025 | 0.00232025 | 0.00232025 | 0.00232025 | 0.00232025 |
| xc3_0.xcmpm.xm1 (pfet lvt) | toxe | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 | 4.23357e-09 |
| xc3_0.xcmpm.xm1 (pfet lvt) | vth (op) | 0.5795 | 0.5411 | 0.5032 | 0.4527 | 0.3919 | 0.3737 | 0.3465 | 0.2748 |

Units: vth0 and vth in V (the pfet's operating vth is printed as a magnitude), u0 in m²/(V·s), toxe in m.

## 3. Workers and layout

There are 16 workers (not "about ten", as `PLAN.md` section 6 says). Each has one evidence branch,
`evidence/temperature-study-W01` … `-W16`. Every one is created from this amendment's commit, which descends from
the plan commit, and none is ever deleted.

| Worker | Instances |
|---|---|
| W01 | XOR3_10738 |
| W02 | XOR3_22458 |
| W03 | XOR3_28686 |
| W04 | XOR3_31830 |
| W05 | XOR3_42982 |
| W06 | XOR3_63563 |
| W07 | ANDOR3_19605, ANDOR3_27970 |
| W08 | ANDOR3_43937, ANDOR3_71766 |
| W09 | ANDOR3_89619, ANDOR3_90979 |
| W10 | ANDOR3_99630 |
| W11 | NOT1_10200, NOT1_11596, NOT1_17654, NOT1_18167, NOT1_21618, NOT1_23690, NOT1_25110 |
| W12 | NOT1_27527, NOT1_28248, NOT1_30693, NOT1_33320, NOT1_34978, NOT1_36269, NOT1_43799 |
| W13 | NOT1_45348, NOT1_46298, NOT1_46744, NOT1_46792, NOT1_47121 (pilot instance), NOT1_50005, NOT1_50547 |
| W14 | NOT1_52486, NOT1_61379, NOT1_65655, NOT1_66347, NOT1_67166, NOT1_70890, NOT1_72534 |
| W15 | NOT1_73719, NOT1_75303, NOT1_75879, NOT1_81179, NOT1_82141, NOT1_83695, NOT1_83833 |
| W16 | NOT1_84665, NOT1_89417, NOT1_89624, NOT1_90909, NOT1_93529, NOT1_94160 |

The 41 NOT1 instances are in sorted order, 7/7/7/7/7/6. Each worker runs `RUNBOOK.sh` once per instance, in the
order listed.

## 4. Staged launch

W01, W07 and W11 start first, each running `RUNBOOK.sh … --controls-only` on its first instance. The 27 °C controls
are not counted runs. The other 13 workers start only after these three pass their controls. A systematic failure at
that stage is handled by a further amendment, before any counted run.

## 5. The second declared substitution: the environment hash

The sealed v6 prediction records `env_sha256`, the hash of the v6 machine's `ENV.json`. That hash covers the
machine's kernel release, uptime and file paths, so no other machine can reproduce it. Control 1 therefore gives
`LAYERED_ENV_SHA256` the published value (the first substitution is the published `inverter_gate.json`, `PLAN.md`
control 1). Each worker also writes its own `ENV.json` with `envcheck_layered4.py env` and records, in
`analysis/ENV_SUBSTITUTION.json`:
- the substituted value;
- its own hash and its own `static_sha256`;
- whether its own hash equals the substituted value (in practice it never does).

## 6. Interrupted steps

A step cut by the platform (container loss, session restart) leaves `status/<step>.started` with no `.ended`.
`RUNBOOK.sh` then lists it and stops. It never restarts a step by itself.

If the step's log shows no simulator failure and no timeout, it is restarted once, from the same inputs, after
approval. Both logs are kept: the cut step's status file and output folder are renamed `.cut1`. A second cut makes
it "not completed".

This rule never applies to a simulator failure or a timeout: those are "not completed" at once. A step that ended,
whatever its exit code, is never run again.

## 7. Denominators

An instance stopped by its 27 °C controls stays in every "/ all 54" denominator, as "controls failed". Its arms are
not run, and its records and summary are still committed.

## 8. Traces

- `trace.raw` files are never committed; their `trace.digest.json` files are.
- `trace.raw` files are deleted only after the records push is verified: `git ls-remote origin <branch>` equals the
  local commit.
- Some traces are kept until the final analysis has been rerun on a second machine, disk permitting:
  - the 27 °C N0 trace;
  - the trace of every run that ends not completed or with a wrong output;
  - the probe of a temperature where such a run occurs.
- Kept traces stay on the worker's local disk. `TRACES.json`, committed, lists every trace as kept or deleted, with
  its size. A kept trace that cannot be preserved (full disk, or the container ends) is lost, and those voltages
  cannot be revisited. `TRACES.json` states this.

## 9. Not verified before launch

- ANDOR3 control 1: the seal regeneration of an instance without a front inverter, where no inverter-gate
  substitution applies. No ANDOR3 stage D ran in the pilot.
- `mmcheck.py` on an XOR3 deck: its device names exist in XOR3 decks, but it has not been run on one.

The staged launch checks both: W07 runs ANDOR3 control 1, and W01 runs XOR3 control 2.

## 10. The guard

`RUNBOOK.sh` refuses to run unless all four conditions hold:
1. HEAD descends from the plan commit.
2. Every tooling file and `PLAN.md` (listed explicitly) is byte-identical to the plan commit, in HEAD and in the
   working tree.
3. `RUNBOOK.sh` and `AMENDMENT_1.md` were each touched by exactly one commit and are unchanged in the working tree.
4. The file being executed is the committed `RUNBOOK.sh`.

`RUNBOOK.sh … --guard-only` runs this check alone. A shallow clone must contain the plan commit (the default depth
does).
