#!/usr/bin/env bash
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
  lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean"
done
lean -DwarningAsError=true MarginAudit.lean
