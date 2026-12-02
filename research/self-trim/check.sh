#!/usr/bin/env bash
# Guarded part: core Lean only, built like research/margin-trim/check.sh.
set -euo pipefail
cd "$(dirname "$0")"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
export LEAN_PATH="$build${LEAN_PATH:+:$LEAN_PATH}"
for module in Target TwoLayerTarget MonotoneTarget MonotoneSupport MonotoneOneSidedTarget \
  LayeredMonotoneTarget LayeredMonotoneRecognition; do
  (cd ../learned-coincidence && lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean")
done
for module in MarginWindow MarginBridge MarginCellTrim MarginUniform MarginStrong; do
  (cd ../margin-trim && lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean")
done
for module in SelfTrim SelfTrimCell SelfTrimRound; do
  lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean"
done
lean -DwarningAsError=true SelfTrimAudit.lean
