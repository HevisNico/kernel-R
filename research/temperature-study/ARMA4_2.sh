#!/bin/bash
# Temperature study: arm A for a network with no front inverter (ANDOR3), AMENDMENT_4.md as corrected by
# AMENDMENT_5.md (this file replaces ARMA4.sh, which is never run). Development only.
# It is RUNBOOK_2.sh's arm A section, run AFTER RUNBOOK_2.sh has ended for the instance, under new step and folder
# names (A4_...), with tchain2.py's chain in place of tchain.py's. The barrier, N0, the deck check and the analysis
# are tchain.py's and analyze_t.py's, unchanged. RUNBOOK_2.sh's own A_T<T> folders and steps are left as they are.
#
#   ARMA4_2.sh INST WORK REPO EVBR [--guard-only]
#
# Same arguments, same WORK/INST, same clone and branch as RUNBOOK_2.sh; the git identity comes from the environment.
# Step rules as RUNBOOK_2.sh: a step that has ended is never run again; a step started and never ended was cut, and this
# script lists it and stops (one restart after the owner's approval, AMENDMENT_1 section 6).
set -u
INST=${1:?INST}; WORK=${2:?WORK}; REPO=${3:?REPO}; EVBR=${4:?EVBR}; MODE=${5:-all}
PLAN_COMMIT=c4b2c6d7cd2bd582f04006146078a4525c625a00
TS=$REPO/research/temperature-study
TOOL_FILES="README.md PLAN.md analyze_t.py arms_bc.sh arms_smoke.sh krwrap.py mmcheck.py readonly.py tchain.py transfer.py"

guard() {
  local bad=0 f n
  git -C "$REPO" merge-base --is-ancestor $PLAN_COMMIT HEAD || { echo "GUARD4: HEAD does not descend from the plan commit"; bad=1; }
  for f in $TOOL_FILES; do
    git -C "$REPO" diff --quiet $PLAN_COMMIT -- research/temperature-study/$f || { echo "GUARD4: $f differs from the plan commit"; bad=1; }
  done
  for f in RUNBOOK_2.sh AMENDMENT_4.md AMENDMENT_5.md tchain2.py ARMA4_2.sh; do
    n=$(git -C "$REPO" log --format=%H origin/research/temperature-study -- research/temperature-study/$f | wc -l)
    [ "$n" = 1 ] || { echo "GUARD4: $f touched by $n commits on research/temperature-study (expected 1)"; bad=1; }
  done
  cmp -s "$0" "$A4/ARMA4_2.sh" || { echo "GUARD4: the script executed is not the committed ARMA4_2.sh"; bad=1; }
  [ -e "$A4/tchain.py" ] && { echo "GUARD4: a copy of tchain.py sits beside tchain2.py"; bad=1; }
  [ $bad = 0 ] && echo "GUARD4: ok (plan $PLAN_COMMIT, arma4_2 $(sha256sum "$A4/ARMA4_2.sh" | cut -c1-16), tchain2 $(sha256sum "$A4/tchain2.py" | cut -c1-16))"
  return $bad
}
# The amendment's files are read from research/temperature-study (fetched), not merged into the evidence branch.
git -C "$REPO" fetch -q origin research/temperature-study:refs/remotes/origin/research/temperature-study || { echo "fetch failed"; exit 1; }
A4=$WORK/a4tools; rm -rf "$A4"; mkdir -p "$A4"
for f in tchain2.py ARMA4_2.sh AMENDMENT_4.md AMENDMENT_5.md; do
  git -C "$REPO" show origin/research/temperature-study:research/temperature-study/$f > "$A4/$f" || { echo "missing $f"; exit 1; }
done
# tchain2.py imports tchain from PYTHONPATH=$TS: the worker's own guarded tchain.py, so that tchain.HERE is $TS and
# krwrap.py is found there (AMENDMENT_5). No copy of tchain.py is made.
guard || exit 1
[ "$MODE" = "--guard-only" ] && exit 0
for v in GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL; do
  [ -n "${!v:-}" ] || { echo "refused: $v is not set"; exit 1; }
done
[ "$(git -C "$REPO" rev-parse --abbrev-ref HEAD)" = "$EVBR" ] || { echo "refused: REPO is not on $EVBR"; exit 1; }

GROUP=${INST%%_*}
[ "$GROUP" = "ANDOR3" ] || { echo "refused: ARMA4_2.sh is for ANDOR3 only (AMENDMENT_4)"; exit 1; }
W=$WORK/$INST; CFG=$W/cfg.json; SD=research/temperature-study/evidence/$INST; TA="0 60 85"
[ -f "$CFG" ] && [ -e "$W/status/c27_refcheck.ended" ] || { echo "refused: RUNBOOK_2.sh has not run for $INST"; exit 1; }
[ "$(cat "$W/analysis/CONTROLS.json" 2>/dev/null)" = '{"controls_ok": true}' ] || { echo "refused: controls not ok"; exit 1; }
pgrep -f "RUNBOOK_2.sh .* $WORK " > /dev/null && { echo "refused: a RUNBOOK_2.sh is running in this WORK (same clone and branch)"; exit 1; }
export PATH=$WORK/lean/lean-4.35.0-linux/bin:$PATH
L=$WORK/freeze/research/layered-networks; SP=$L/specs/andor3.json

cut=$(for s in "$W"/status/A4_*.started; do [ -e "$s" ] || continue; [ -e "${s%.started}.ended" ] || basename "${s%.started}"; done)
if [ -n "$cut" ]; then echo "INTERRUPTED steps (started, never ended), not restarted:"; echo "$cut"; exit 3; fi
step() {
  local n=$1; shift; local s=$W/status/$n
  [ -e "$s.ended" ] && { echo "skip $n (ended, rc $(cat "$s.ended"))"; return "$(cat "$s.ended")"; }
  date -u +%FT%TZ > "$s.started"
  "$@" > "$W/status/$n.out" 2>&1; local rc=$?
  echo $rc > "$s.ended"; echo "step $n rc $rc"; return $rc
}
par() {
  local pre=$1 temps=$2; shift 2; local t x a
  for t in $temps; do
    while [ "$(jobs -rp | wc -l)" -ge 4 ]; do wait -n; done
    a=(); for x in "$@"; do a+=("${x//@T@/$t}"); done
    step "${pre}_T$t" "${a[@]}" &
  done
  wait
}
push_verified() {
  git -C "$REPO" push -q origin "$EVBR" || return 1
  [ "$(git -C "$REPO" ls-remote origin "refs/heads/$EVBR" | cut -f1)" = "$(git -C "$REPO" rev-parse HEAD)" ]
}

# ---------------------------------------------------------------- arm A at T, the chain without inverters= (tchain2.py)
par A4_chain "$TA" env PYTHONPATH="$TS" python3 -B "$A4/tchain2.py" chain "$CFG" "$W/A4_T@T@" @T@
if [ ! -e "$W/status/A4_sealpush.ended" ]; then
  date -u +%FT%TZ > "$W/status/A4_sealpush.started"
  n=0
  for T in $TA; do [ -d "$W/A4_T$T/seal" ] && mkdir -p "$REPO/$SD/A4_T$T/seal" && cp "$W/A4_T$T/seal/"* "$REPO/$SD/A4_T$T/seal/" && n=$((n+1)); done
  if [ $n -gt 0 ]; then
    git -C "$REPO" add "$SD" && git -C "$REPO" commit -q -m "Temperature study: $INST, arm A seals at T (amendment 4), before any network run at T" \
      && push_verified; rc=$?
  else
    echo "no seal at any T: nothing committed or pushed"; rc=0
  fi
  git -C "$REPO" rev-parse HEAD > "$W/status/A4_sealpush.commit"; echo $rc > "$W/status/A4_sealpush.ended"
fi
SEALC=$(cat "$W/status/A4_sealpush.commit")
par A4_barrier "$TA" python3 -B "$TS/tchain.py" barrier "$W/A4_T@T@" "$REPO" "$SEALC" "$SD/A4_T@T@/seal"
par A4_n0 "$TA" python3 -B "$TS/tchain.py" n0 "$CFG" "$W/A4_T@T@" @T@ require_barrier=1 name=N0
par A4_check "$TA" python3 -B "$TS/tchain.py" check "$W/A4_T@T@" @T@

# ---------------------------------------------------------------- analysis per run (frozen analyze_t.py)
for T in $TA; do
  python3 -B "$TS/analyze_t.py" run A "$SP" "$W/A4_T$T/V5/prediction.json" "$W/A4_T$T/N0/noisy_record.json" --json "$W/analysis/A4_T$T.json" > /dev/null
done

# ---------------------------------------------------------------- records commit (never trace.raw), verified push
for T in $TA; do
  rsync -a --exclude trace.raw --exclude blocks.spice --exclude .spiceinit --exclude 'inv/**/trace.txt' --exclude 'inv/**/ngspice.log' --exclude 'inv/**/input.spice' \
    "$W/A4_T$T" "$REPO/$SD/" 2>/dev/null
  [ -f "$W/analysis/A4_T$T.json" ] && mkdir -p "$REPO/$SD/analysis" && cp "$W/analysis/A4_T$T.json" "$REPO/$SD/analysis/"
done
mkdir -p "$REPO/$SD/status" && cp "$W"/status/A4_* "$REPO/$SD/status/"
git -C "$REPO" add "$SD" && git -C "$REPO" commit -q -m "Temperature study: $INST, records of arm A (amendment 4)"
push_verified || { echo "records push not verified: no trace.raw is deleted"; exit 1; }

# ---------------------------------------------------------------- traces of A4 runs: delete after the verified push,
# except those of a run that is not completed or does not agree (as RUNBOOK_2.sh)
python3 - <<EOF
import glob, json, os
W = "$W"; out = dict(kept=[], deleted=[], note="kept traces are on the worker's local disk only")
for p in sorted(glob.glob(W + "/A4_T*/**/trace.raw", recursive=True)):
    top = os.path.relpath(p, W).split(os.sep)[0]
    f = os.path.join(W, "analysis", top + ".json")
    d = json.load(open(f)) if os.path.exists(f) else {}
    keep = not (d.get("status") == "compared" and d.get("summary", {}).get("agree") is True)
    row = dict(path=os.path.relpath(p, W), size=os.path.getsize(p))
    if keep: out["kept"].append(row)
    else: os.remove(p); out["deleted"].append(row)
json.dump(out, open(os.path.join(W, "TRACES_A4.json"), "w"), indent=1)
EOF
cp "$W/TRACES_A4.json" "$REPO/$SD/TRACES_A4.json"
git -C "$REPO" add "$SD/TRACES_A4.json" && git -C "$REPO" commit -q -m "Temperature study: $INST, the trace list of arm A (amendment 4)"
push_verified || echo "TRACES_A4.json push not verified"
echo "done arm A (amendment 4): $INST"
