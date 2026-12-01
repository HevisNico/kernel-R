import MarginWindow
import MarginBridge

/-! Axiom audit of the margin-trim study. Every constant declared in the two
study modules may use only `propext`, `Classical.choice` and `Quot.sound`. -/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
  let modules := #[`MarginWindow, `MarginBridge]
  for (name, info) in env.constants.toList do
    if let some idx := env.getModuleIdxFor? name then
      unless modules.contains env.header.moduleNames[idx.toNat]! do continue
      if info.isAxiom then throwError "Unexpected margin-trim axiom {name}"
      for ax in ← collectAxioms name do
        unless allowed.contains ax do throwError "Unexpected axiom {ax} in {name}"

open LearnedCoincidence.MarginTrim

#print axioms isFirstReach_iff
#print axioms trainClauses_iff_window
#print axioms windowCount_eq
#print axioms windowCount_zero
#print axioms allRoom_count
#print axioms allRoom_fraction
#print axioms trim_exists
#print axioms window_centre_iff
#print axioms window_exists_iff
#print axioms trim_centre
#print axioms window_of_near
#print axioms window_all_near_iff
#print axioms cell_stop_spec
#print axioms cell_groupScore_affine
#print axioms cell_train_iff_window
#print axioms cell_anchor_iff
#print axioms cell_valid_copy_iff
#print axioms cell_valid_both_iff
#print axioms cell_valid_either_iff
