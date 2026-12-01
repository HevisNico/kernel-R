import MarginNative

/-! Axiom audit of the native part of the margin-trim study. Every constant
declared in `MarginWindow` and `MarginNative` may use only `propext`,
`Classical.choice` and `Quot.sound`. -/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
  let modules := #[`MarginWindow, `MarginNative]
  for (name, info) in env.constants.toList do
    if let some idx := env.getModuleIdxFor? name then
      unless modules.contains env.header.moduleNames[idx.toNat]! do continue
      if info.isAxiom then throwError "Unexpected margin-trim axiom {name}"
      for ax in ← collectAxioms name do
        unless allowed.contains ax do throwError "Unexpected axiom {ax} in {name}"

open LearnedCoincidence.MarginTrim.Native

#print axioms pulseFires_rest_iff
#print axioms native_stop_iff
#print axioms rfirstReach_exists
#print axioms rphase_pos_le
#print axioms native_clauses_iff
#print axioms native_window_iff
#print axioms restPeak_margins
#print axioms firingLogGain_band_gap
#print axioms native_window_needIs
#print axioms native_window_trained
#print axioms native_trim_shift
#print axioms native_trim_exists
#print axioms native_trim_needed
#print axioms native_centre_iff
#print axioms needCentre_phase
#print axioms cap_lower
#print axioms firingLogGain_le_log_cap
#print axioms trimmed_start_below_cap
#print axioms trained_below_cap
#print axioms isFirstReach_cast
#print axioms phaseAt_cast
