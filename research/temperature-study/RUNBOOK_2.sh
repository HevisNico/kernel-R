#!/bin/bash
# Temperature study: the runbook for one instance, revision 2 (AMENDMENT_2.md; it supersedes RUNBOOK.sh).
# Development, not preregistered. Identical to RUNBOOK.sh except (a) the files excluded from the records commit
# (the inverter gate's raw SPICE traces, ngspice logs and decks, whose sha256 are recorded in each MEASURE.json) and
# (b) the guard, which names this file and AMENDMENT_2.md. No run, option, date or comparison changes.
# The worker's clone must carry the refspec of AMENDMENT_2.md section 1 before the first run.
#
#   RUNBOOK_2.sh INST WORK REPO EVBR [--guard-only | --controls-only]
#
# INST   the instance (e.g. NOT1_21618); WORK a scratch directory on local disk; REPO the worker's clone of kernel-R,
# checked out on EVBR (its evidence branch, created from the amendment commit); EVBR that branch's name.
# --guard-only     run the guard and exit (0 when it holds).
# --controls-only  setup, guard and the 27 C controls only: no commit, no push, no arm (the staged launch's first step).
# The git identity of every commit comes from the environment (GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME,
# GIT_COMMITTER_EMAIL), which must be set; no identity is written here.
#
# STEPS AND RESTARTS. Every step writes WORK/INST/status/<step>.started before it begins and <step>.ended (its exit
# code) when it returns. A step that has ended, with any exit code, is never run again (a failure stays a failure).
# A step with .started and no .ended was cut (container loss, session restart): this script then lists it and stops,
# whatever else remains. It never restarts a step by itself. A cut step whose log shows no simulator failure and no
# timeout may be restarted once, after approval: rename status/<step>.started to <step>.started.cut1 and the step's
# output folder to <folder>.cut1 (both kept), then run this script again. A second cut is "not completed".
set -u
INST=${1:?INST}; WORK=${2:?WORK}; REPO=${3:?REPO}; EVBR=${4:?EVBR}; MODE=${5:-all}
PLAN_COMMIT=c4b2c6d7cd2bd582f04006146078a4525c625a00
TS=$REPO/research/temperature-study
TOOL_FILES="README.md PLAN.md analyze_t.py arms_bc.sh arms_smoke.sh krwrap.py mmcheck.py readonly.py tchain.py transfer.py"

# ---------------------------------------------------------------- the guard
# (1) every tooling file and PLAN.md is byte-identical to the plan commit, in HEAD and in the working tree;
# (2) RUNBOOK.sh, AMENDMENT_1.md, RUNBOOK_2.sh and AMENDMENT_2.md were committed once (one commit touches each) and
#     are unchanged in the working tree;
# (3) the file being executed is the committed RUNBOOK_2.sh; (4) HEAD descends from the plan commit.
guard() {
  local bad=0 f n
  git -C "$REPO" merge-base --is-ancestor $PLAN_COMMIT HEAD || { echo "GUARD: HEAD does not descend from the plan commit"; bad=1; }
  for f in $TOOL_FILES; do
    git -C "$REPO" diff --quiet $PLAN_COMMIT HEAD -- research/temperature-study/$f || { echo "GUARD: $f differs from the plan commit"; bad=1; }
    git -C "$REPO" diff --quiet HEAD -- research/temperature-study/$f || { echo "GUARD: $f modified in the working tree"; bad=1; }
  done
  for f in RUNBOOK.sh AMENDMENT_1.md RUNBOOK_2.sh AMENDMENT_2.md; do
    n=$(git -C "$REPO" log --format=%H -- research/temperature-study/$f | wc -l)
    [ "$n" = 1 ] || { echo "GUARD: $f touched by $n commits (expected 1)"; bad=1; }
    git -C "$REPO" diff --quiet HEAD -- research/temperature-study/$f || { echo "GUARD: $f modified in the working tree"; bad=1; }
  done
  cmp -s "$0" "$TS/RUNBOOK_2.sh" || { echo "GUARD: the script executed is not $TS/RUNBOOK_2.sh"; bad=1; }
  [ $bad = 0 ] && echo "GUARD: ok (plan $PLAN_COMMIT, runbook_2 $(sha256sum "$TS/RUNBOOK_2.sh" | cut -c1-16))"
  return $bad
}
guard || exit 1
[ "$MODE" = "--guard-only" ] && exit 0
if [ "$MODE" != "--controls-only" ]; then
  for v in GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL; do
    [ -n "${!v:-}" ] || { echo "refused: $v is not set"; exit 1; }
  done
  [ "$(git -C "$REPO" rev-parse --abbrev-ref HEAD)" = "$EVBR" ] || { echo "refused: REPO is not on $EVBR"; exit 1; }
fi

GROUP=${INST%%_*}; SEED=${INST#*_}; SPEC=specs/$(echo "$GROUP" | tr A-Z a-z).json
W=$WORK/$INST; mkdir -p "$W/status" "$W/analysis"
GRID="-40 -20 0 60 70 85 125"
TA="0 60 85"; [ "$GROUP" = "NOT1" ] && TA="$GRID"
SD=research/temperature-study/evidence/$INST

cut=$(for s in "$W"/status/*.started; do [ -e "$s" ] || continue; [ -e "${s%.started}.ended" ] || basename "${s%.started}"; done)
if [ -n "$cut" ]; then echo "INTERRUPTED steps (started, never ended), not restarted:"; echo "$cut"; exit 3; fi

step() {                                             # step NAME COMMAND...: once, recorded
  local n=$1; shift; local s=$W/status/$n
  [ -e "$s.ended" ] && { echo "skip $n (ended, rc $(cat "$s.ended"))"; return "$(cat "$s.ended")"; }
  date -u +%FT%TZ > "$s.started"
  "$@" > "$W/status/$n.out" 2>&1; local rc=$?
  echo $rc > "$s.ended"; echo "step $n rc $rc"; return $rc
}
par() {                                              # par NAME_PREFIX 'TEMPS' COMMAND-WITH-@T@: up to 4 at once
  local pre=$1 temps=$2; shift 2; local t x a
  for t in $temps; do
    while [ "$(jobs -rp | wc -l)" -ge 4 ]; do wait -n; done
    a=(); for x in "$@"; do a+=("${x//@T@/$t}"); done
    step "${pre}_T$t" "${a[@]}" &
  done
  wait
}

# ---------------------------------------------------------------- 0. setup (once per container)
setup() {
  set -e
  apt-get update -qq && apt-get install -y -qq ngspice zstd rsync
  echo "820658317b0b54035208da41936fd6871ce924036e5ea4113a4168b821b7fc45  /usr/bin/ngspice" | sha256sum -c -
  python3 --version | grep -q "3.13.18"
  pip install -q numpy==2.3.5 matplotlib==3.10.7
  mkdir -p "$WORK/lean"; cd "$WORK/lean"
  curl -sSL -o lean.tar.zst https://github.com/leanprover/lean4/releases/download/v4.35.0/lean-4.35.0-linux.tar.zst
  echo "7289597a44543246c9227b8cae501767e095ce17f6d448b95fc4a8dc97268f6d  lean.tar.zst" | sha256sum -c -
  tar --zstd -xf lean.tar.zst
  echo "bf8d54e4714cc4b03d3f6bb34c83b7202b87e49c8bfcbff6895c085bb90ceb38  lean-4.35.0-linux/bin/lean" | sha256sum -c -
  git -C "$REPO" fetch -q origin 08a14148781db28616636ce7748b0e5dcc2869a3 458bc7a6d763127ff2fe0214e2cb79a1a6549f9b d599300d51fcf3a1a4c33d103b89827f8ac4da41
  git -C "$REPO" worktree add --detach "$WORK/freeze" 08a14148781db28616636ce7748b0e5dcc2869a3
  git -C "$REPO" worktree add --detach "$WORK/noise" 458bc7a6d763127ff2fe0214e2cb79a1a6549f9b
  git -C "$REPO" worktree add --detach "$WORK/kit" d599300d51fcf3a1a4c33d103b89827f8ac4da41
  (cd "$WORK/freeze/research/circuit" && sh fetch_pdk.sh)
  for t in noise kit; do
    git clone -q --shared "$WORK/freeze/research/circuit/pdk" "$WORK/$t/research/circuit/pdk"
    git -C "$WORK/$t/research/circuit/pdk" checkout -q 1232782c1b9fab3aacda74d67ce7c92bf7da8105
  done
  for t in freeze noise kit; do [ -z "$(git -C "$WORK/$t" status --porcelain)" ]; done
  export PATH=$WORK/lean/lean-4.35.0-linux/bin:$PATH
  cd "$WORK/freeze/research/layered-networks"
  python3 -B envcheck_layered4.py > "$WORK/ENVCHECK.json"
  python3 -B -c "import sys; sys.path.insert(0, '.'); import campaign; campaign.build_kernel('$WORK')"
  touch "$WORK/SETUP_OK"
}
if [ ! -f "$WORK/SETUP_OK" ]; then (setup) || { echo "setup failed"; exit 1; }; fi
export PATH=$WORK/lean/lean-4.35.0-linux/bin:$PATH
L=$WORK/freeze/research/layered-networks; SP=$L/$SPEC

# ---------------------------------------------------------------- CFG of INST, from the v6 evidence
if [ ! -f "$W/cfg.json" ]; then
  git -C "$REPO" fetch -q origin evidence/campaign-v6-analysis || exit 1
  M=$(git -C "$REPO" show origin/evidence/campaign-v6-analysis:research/layered-networks/campaign-v6/analysis/RESULTS.json \
      | python3 -c "import json,sys; print(json.load(sys.stdin)['instances']['$INST']['machine'])") || exit 1
  git -C "$REPO" fetch -q origin evidence/campaign-v6-$M evidence/campaign-v6-records-$M || exit 1
  mkdir -p "$W/pub"
  git -C "$REPO" archive origin/evidence/campaign-v6-$M research/layered-networks/campaign-v6/results/$M/$INST | tar -x -C "$W/pub"
  git -C "$REPO" archive origin/evidence/campaign-v6-records-$M research/layered-networks/campaign-v6/records/$M/$INST | tar -x -C "$W/pub"
  echo "$M" > "$W/MACHINE"
  python3 - <<EOF || exit 1
import json
pub = "$W/pub/research/layered-networks/campaign-v6/results/$M/$INST"
argv = json.load(open(pub + "/status/N0.json"))["steps"]["N0"]["argv"]
kw = dict(a.split("=", 1) for a in argv if a.startswith(("seal_log=", "seal_branch=")))
env = json.load(open(pub + "/V5/prediction.json"))["env_sha256"]
json.dump(dict(spec="$SPEC", seed=int("$SEED"), freeze="$WORK/freeze", noise="$WORK/noise", kit="$WORK/kit",
               kernel_build="$WORK/kernel_build", env_sha256=env, seal_log=kw["seal_log"], seal_branch=kw["seal_branch"],
               lean_bin="$WORK/lean/lean-4.35.0-linux/bin", frozen_at=27), open("$W/cfg.json", "w"), indent=1)
EOF
fi
M=$(cat "$W/MACHINE"); CFG=$W/cfg.json
PUBR=$W/pub/research/layered-networks/campaign-v6/results/$M/$INST
SEALDIR=$W/pub/research/layered-networks/campaign-v6/records/$M/$INST/seal; SEAL=$SEALDIR/$INST.json

# the second declared substitution: env_sha256 is the published one; this worker's own beside it
if [ ! -f "$W/analysis/ENV_SUBSTITUTION.json" ]; then
  (cd "$L" && python3 -B envcheck_layered4.py env "$W/own_env" > /dev/null)
  python3 - <<EOF
import hashlib, json
own = hashlib.sha256(open("$W/own_env/ENV.json", "rb").read()).hexdigest()
pub = json.load(open("$CFG"))["env_sha256"]
static = json.load(open("$W/own_env/ENV.json"))["static_sha256"]
json.dump(dict(substituted_env_sha256=pub, own_env_sha256=own, own_static_sha256=static, equal=own == pub),
          open("$W/analysis/ENV_SUBSTITUTION.json", "w"), indent=1)
EOF
fi

# ---------------------------------------------------------------- 1. controls at 27 C (not counted runs)
step c27_chain python3 -B "$TS/tchain.py" chain "$CFG" "$W/T27" 27
sealcheck() {                                        # control 1, with the declared inverter-gate substitution
  local X=$W/T27_sealcheck; rm -rf "$X"; mkdir -p "$X" && cp -r "$W/T27/D" "$X/D" && rm -f "$X/D/prediction.json"
  local INV=()
  if [ -f "$PUBR/inv/inverter_gate.json" ]; then mkdir -p "$X/inv" && cp "$PUBR/inv/inverter_gate.json" "$X/inv/"; INV=(inverters=$X/inv/inverter_gate.json); fi
  ( cd "$L" && export LAYERED_KERNEL_BUILD=$WORK/kernel_build \
      LAYERED_ENV_SHA256=$(python3 -c "import json; print(json.load(open('$CFG'))['env_sha256'])") \
    && python3 -B stage_d6.py predict "$SP" "$X/D" "${INV[@]}" > "$X/predict.log" 2>&1 \
    && python3 -B stage_d7.py augment "$SP" "$X/D" "$X/V5" "${INV[@]}" > "$X/v5.log" 2>&1 \
    && python3 -B stage_d6.py seal "$X/seal" "$X/V5" > "$X/seal.log" 2>&1 )
  local ok=true f; for f in $(ls "$SEALDIR"); do cmp -s "$SEALDIR/$f" "$X/seal/$f" || ok=false; done
  echo "{\"control1_seal_identical\": $ok, \"substitution\": $([ ${#INV[@]} -gt 0 ] && echo '"published inverter_gate.json"' || echo null)}" > "$W/analysis/CONTROL1.json"
  [ $ok = true ]
}
step c27_seal sealcheck
step c27_n0 python3 -B "$TS/tchain.py" n0 "$CFG" "$W/T27" 27
n0check() {
  python3 - <<EOF
import json, sys
a = json.load(open("$W/T27/N0/noisy_record.json")); b = json.load(open("$PUBR/N0/noisy_record.json"))
da = json.load(open("$W/T27/N0/trace.digest.json")); db = json.load(open("$PUBR/N0/trace.digest.json"))
a.pop("cost"); b.pop("cost")
r = dict(record_identical_but_cost=a == b,
         trace_identical_but_date=all(da[k] == db[k] for k in ("size", "header_sha256_without_date", "data_sha256")))
json.dump(r, open("$W/analysis/CONTROL_N0.json", "w")); sys.exit(0 if all(r.values()) else 1)
EOF
}
step c27_n0check n0check
step c27_preset python3 -B "$TS/transfer.py" preset "$W/T27/N0" "$W/preset27.json" mode=u
step c27_ref python3 -B "$TS/tchain.py" readonly "$CFG" "$W/T27" 27 preset="$W/preset27.json" name=B27q
refcheck() {
  python3 -B "$TS/analyze_t.py" run B "$SP" "$SEAL" "$W/T27/B27q/readonly_record.json" "$W/T27/N0/noisy_record.json" \
    --json "$W/analysis/REF27.json" > /dev/null
  python3 - <<EOF
import json, sys
d = json.load(open("$W/analysis/REF27.json"))
ok = d.get("status") == "compared"
m = max(abs(v) for row in d["u_drift_mV"] for vs in row.values() for v in vs) if ok else None
r = dict(control4_agree=bool(ok and d["summary"]["agree"]), max_abs_du_mV=m, ok=bool(ok and d["summary"]["agree"] and m <= 0.001))
json.dump(r, open("$W/analysis/CONTROL4.json", "w")); sys.exit(0 if r["ok"] else 1)
EOF
}
step c27_refcheck refcheck
if [ "$GROUP" = "ANDOR3" ]; then
  echo '{"control2": "not run", "why": "the frozen mmcheck.py device list names front-inverter devices (xn0.*) that ANDOR3 decks lack (AMENDMENT_1.md, point 1)"}' > "$W/analysis/CONTROL2.json"
else
  mmdecks() {
    mkdir -p "$W/mm"; local T
    for T in -40 -20 0 27 60 70 85 125; do
      if [ $T = 27 ]; then (cd "$L" && python3 -B stage_d6.py deck "$SP" "$W/mm/deck_T$T.spice" overlay=config_inverter_c5.json) || return 1
      else (cd "$L" && python3 -B "$TS/krwrap.py" temp=$T log="$W/mm/WRAP_LOG.jsonl" -- "$L/stage_d6.py" deck "$SP" "$W/mm/deck_T$T.spice" overlay=config_inverter_c5.json) || return 1; fi
    done
  }
  step c27_mmdecks mmdecks
  step c27_mmcheck python3 -B "$TS/mmcheck.py" "$SEED" "$WORK/freeze/research/circuit/pdk" "$W/analysis/MMCHECK.json" \
    $(for T in -40 -20 0 27 60 70 85 125; do echo "$W/mm/deck_T$T.spice"; done)
fi
CONTROLS_OK=1
for s in c27_chain c27_seal c27_n0 c27_n0check c27_preset c27_ref c27_refcheck; do [ "$(cat "$W/status/$s.ended" 2>/dev/null)" = 0 ] || CONTROLS_OK=0; done
[ "$GROUP" != "ANDOR3" ] && [ "$(cat "$W/status/c27_mmcheck.ended" 2>/dev/null)" != 0 ] && CONTROLS_OK=0
echo "{\"controls_ok\": $([ $CONTROLS_OK = 1 ] && echo true || echo false)}" > "$W/analysis/CONTROLS.json"
echo "controls ok: $CONTROLS_OK"
[ "$MODE" = "--controls-only" ] && exit $((1 - CONTROLS_OK))

push_verified() {                                    # push EVBR, then require the remote tip to equal HEAD
  git -C "$REPO" push -q origin "$EVBR" || return 1
  [ "$(git -C "$REPO" ls-remote origin "refs/heads/$EVBR" | cut -f1)" = "$(git -C "$REPO" rev-parse HEAD)" ]
}

if [ $CONTROLS_OK = 1 ]; then
  # ---------------------------------------------------------------- 2. arm A: stage D at T, seal pushed, barrier, N0 at T
  par A_chain "$TA" python3 -B "$TS/tchain.py" chain "$CFG" "$W/A_T@T@" @T@
  if [ ! -e "$W/status/A_sealpush.ended" ]; then
    date -u +%FT%TZ > "$W/status/A_sealpush.started"
    for T in $TA; do [ -d "$W/A_T$T/seal" ] && mkdir -p "$REPO/$SD/A_T$T/seal" && cp "$W/A_T$T/seal/"* "$REPO/$SD/A_T$T/seal/"; done
    git -C "$REPO" add "$SD" && git -C "$REPO" commit -q -m "Temperature study: $INST, arm A seals at T, before any network run at T"
    push_verified; rc=$?; git -C "$REPO" rev-parse HEAD > "$W/status/A_sealpush.commit"; echo $rc > "$W/status/A_sealpush.ended"
  fi
  SEALC=$(cat "$W/status/A_sealpush.commit")
  par A_barrier "$TA" python3 -B "$TS/tchain.py" barrier "$W/A_T@T@" "$REPO" "$SEALC" "$SD/A_T@T@/seal"
  par A_n0 "$TA" python3 -B "$TS/tchain.py" n0 "$CFG" "$W/A_T@T@" @T@ require_barrier=1 name=N0
  par A_check "$TA" python3 -B "$TS/tchain.py" check "$W/A_T@T@" @T@

  # ---------------------------------------------------------------- 3. arms B and C, both variants, 3 read-only passes
  par BC "$GRID" sh "$TS/arms_bc.sh" "$CFG" "$W/BC_T@T@" @T@ "$W/preset27.json" "$W/T27/B27q" 3
  par BC_check "$GRID" python3 -B "$TS/tchain.py" check "$W/BC_T@T@" @T@

  # ---------------------------------------------------------------- 4. analysis per run
  for T in $TA; do
    python3 -B "$TS/analyze_t.py" run A "$SP" "$W/A_T$T/V5/prediction.json" "$W/A_T$T/N0/noisy_record.json" --json "$W/analysis/A_T$T.json" > /dev/null
  done
  for T in $GRID; do for v in i ii; do
    python3 -B "$TS/analyze_t.py" run B "$SP" "$SEAL" "$W/BC_T$T/B_$v/readonly_record.json" "$W/T27/N0/noisy_record.json" --json "$W/analysis/B${v}_T$T.json" > /dev/null
    python3 -B "$TS/analyze_t.py" run C "$SP" "$SEAL" "$W/BC_T$T/C_$v/noisy_record.json" "$W/T27/N0/noisy_record.json" --json "$W/analysis/C${v}_T$T.json" > /dev/null
  done; done
fi

# ---------------------------------------------------------------- one summary per instance (a concatenation, no computation)
python3 - <<EOF
import glob, json, os
out = dict(instance="$INST", group="$GROUP", machine="$M", pilot_instance="$INST" == "NOT1_47121",
           control2_not_run="$GROUP" == "ANDOR3", controls_ok=$([ $CONTROLS_OK = 1 ] && echo True || echo False),
           status="completed controls" if $CONTROLS_OK else "controls failed", runs={}, eligibility_at_T={}, steps={})
for f in sorted(glob.glob("$W/analysis/*.json")):
    out["runs"][os.path.basename(f)[:-5]] = json.load(open(f))
for d in sorted(glob.glob("$W/A_T*/V5/prediction.json")):
    p = json.load(open(d))
    out["eligibility_at_T"][d.split("/")[-3]] = dict(eligible_K0=p["eligible_K0"], room_K3=p["room_K3"], v5=p["v5"]["eligibility"])
for s in sorted(glob.glob("$W/status/*.started")):
    n = os.path.basename(s)[:-8]; e = s[:-8] + ".ended"
    out["steps"][n] = open(e).read().strip() if os.path.exists(e) else "cut"
json.dump(out, open("$W/SUMMARY_$INST.json", "w"), indent=1)
EOF

# ---------------------------------------------------------------- records commit (never trace.raw), verified push
rsync -a --exclude pdk --exclude blocks.spice --exclude .spiceinit --exclude lean_build --exclude kernel_build \
  --exclude pub --exclude trace.raw \
  --exclude 'inv/**/trace.txt' --exclude 'inv/**/ngspice.log' --exclude 'inv/**/input.spice' "$W/" "$REPO/$SD/"
git -C "$REPO" add "$SD" && git -C "$REPO" commit -q -m "Temperature study: $INST, records of every run, analysis and summary"
push_verified || { echo "records push not verified: no trace.raw is deleted"; exit 1; }

# ---------------------------------------------------------------- traces: delete only after the verified push
# Kept: T27/N0, and every run that is not completed or does not agree (and the probe of a temperature with such a
# run). Kept traces stay on this disk; if the disk cannot hold them, or when this container ends, they are lost and
# TRACES.json says so.
python3 - <<EOF
import glob, hashlib, json, os
W = "$W"; out = dict(kept=[], deleted=[], note="kept traces are on the worker's local disk only; they are lost when the container ends unless copied")
def agree(name):
    f = os.path.join(W, "analysis", name + ".json")
    if not os.path.exists(f): return False
    d = json.load(open(f)); return d.get("status") == "compared" and d["summary"].get("agree") is True
for p in sorted(glob.glob(W + "/**/trace.raw", recursive=True)):
    rel = os.path.relpath(p, W); parts = rel.split(os.sep); run = parts[-2]; top = parts[0]
    if rel == os.path.join("T27", "N0", "trace.raw"): keep = True
    elif top == "T27" and run == "B27q": keep = not agree("REF27")
    elif top.startswith("A_T"): keep = not agree("A_" + top[2:])
    elif top.startswith("BC_T"):
        T = top[3:]
        if run == "B_probe": keep = not all(agree(f"{k}{v}_{T}") for k in "BC" for v in ("i", "ii"))
        elif run.startswith(("B_", "C_")) and run[2:] in ("i", "ii"): keep = not agree(f"{run[0]}{run[2:]}_{T}")
        else: keep = False
    else: keep = False
    row = dict(path=rel, size=os.path.getsize(p))
    if keep: out["kept"].append(row)
    else: os.remove(p); out["deleted"].append(row)
json.dump(out, open(os.path.join(W, "TRACES.json"), "w"), indent=1)
EOF
cp "$W/TRACES.json" "$REPO/$SD/TRACES.json"
git -C "$REPO" add "$SD/TRACES.json" && git -C "$REPO" commit -q -m "Temperature study: $INST, the trace list (kept and deleted)"
push_verified || echo "TRACES.json push not verified"
echo "done: $INST"
