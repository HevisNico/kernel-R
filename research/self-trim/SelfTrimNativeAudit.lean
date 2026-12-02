import SelfTrimNative
import SelfTrimNativeRound

/-! Axiom audit of the native self-trim study. Every constant declared in
`SelfTrimNative` and `SelfTrimNativeRound` may use only `propext`, `Classical.choice` and `Quot.sound`. -/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
  let modules := #[`SelfTrimNative, `SelfTrimNativeRound]
  for (name, info) in env.constants.toList do
    if let some idx := env.getModuleIdxFor? name then
      unless modules.contains env.header.moduleNames[idx.toNat]! do continue
      if info.isAxiom then throwError "Unexpected self-trim axiom {name}"
      for ax in ← collectAxioms name do
        unless allowed.contains ax do throwError "Unexpected axiom {ax} in {name}"

open LearnedCoincidence.SelfTrim.Native

#print axioms dose_range
#print axioms trim_levels
#print axioms native_self_trim
#print axioms native_self_window_iff
#print axioms native_self_window_exists_iff
#print axioms native_self_needIs
#print axioms native_self_needIs_centred
#print axioms native_self_trained
#print axioms firingLogGain_lt
#print axioms fireLevel_span
#print axioms quiet_of_peak
#print axioms quiet_of_gap
#print axioms native_trim_write
#print axioms native_self_trim_write
#print axioms doseParameters_ready
#print axioms native_write_shift
#print axioms native_rule_phase
#print axioms native_rule_window
#print axioms native_rule_needIs
#print axioms rules_realisable
#print axioms native_skip_needIs
#print axioms native_skip_needIs_bound
#print axioms native_raise_needIs
#print axioms native_near_needIs
