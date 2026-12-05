#!/usr/bin/env bash
# Compile the order-necessity formalisation against the pinned core package
# (proof/lean, Mathlib v4.35.0) and the unmodified learned-coincidence cell.
# Requires `lake build` to have run in proof/lean (as in CI's build-lean action).
set -euo pipefail
cd "$(dirname "$0")"
repo=$(git rev-parse --show-toplevel)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
core="$repo/proof/lean"
dependencies=$(cd "$core" && lake env printenv LEAN_PATH)
export LEAN_PATH="$build:$core/.lake/build/lib/lean:$dependencies"
(
  cd "$repo/research/learned-coincidence"
  for module in Target TwoLayerTarget MonotoneTarget MonotoneSupport MonotoneOneSidedTarget \
    LayeredMonotoneTarget; do
    lean -o "$build/$module.olean" "$module.lean"
  done
)
for module in OrderNecessity OrderBridge OrderHidden OrderOffsets OrderBridgeOffsets OrderTwoPort OrderSufficiency OrderLocation OrderKey OrderRigidity OrderDamage OrderOTM; do
  lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean"
done
audit=$(lean -DwarningAsError=true OrderAudit.lean)
printf '%s\n' "$audit"
if grep -q sorryAx <<<"$audit"; then
  echo 'sorryAx found' >&2
  exit 1
fi
