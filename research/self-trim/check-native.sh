#!/usr/bin/env bash
# Native part: needs the Mathlib-based native package of research/recursive-learning.
set -euo pipefail
cd "$(dirname "$0")"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
native=../recursive-learning/native
(cd "$native" && lake exe cache get && lake build Search.NeedTolerance Search.SuccessiveSearch) >&2
native_path=$(cd "$native" && lake env printenv LEAN_PATH)
export LEAN_PATH="$build:$native_path"
for module in MarginWindow MarginNative; do
  (cd ../margin-trim && lean -DwarningAsError=true -o "$build/$module.olean" "$module.lean")
done
lean -DwarningAsError=true -o "$build/SelfTrimNative.olean" SelfTrimNative.lean
lean -DwarningAsError=true -o "$build/SelfTrimNativeRound.olean" SelfTrimNativeRound.lean
lean -DwarningAsError=true SelfTrimNativeAudit.lean
