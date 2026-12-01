import MarginWindow
import MarginBridge
import MarginCellTrim
import MarginUniform
import MarginStrong

/-! Axiom audit of the margin-trim study. Every constant declared in the
study modules may use only `propext`, `Classical.choice` and `Quot.sound`. -/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
  let modules := #[`MarginWindow, `MarginBridge, `MarginCellTrim, `MarginUniform, `MarginStrong]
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
#print axioms trim_spec
#print axioms trim_target_needed
#print axioms firstReach_shift
#print axioms split_exists_iff
#print axioms exists_phase_iff
#print axioms centre_anchor_iff
#print axioms trim_groupScore
#print axioms cell_stop_of_firstReach
#print axioms cell_group_iff
#print axioms trimmed_copy_valid_iff
#print axioms copy_centred_valid_iff
#print axioms copy_centred_valid
#print axioms trimmed_either_valid_iff
#print axioms either_centred_valid_iff
#print axioms trimmed_both_valid_iff
#print axioms both_split_iff
#print axioms both_silent_split_iff
#print axioms both_centred_silent_split_iff
#print axioms both_centred_valid
#print axioms node_valid_trim
#print axioms phaseOf_spec
#print axioms phaseAt_eq_phaseOf
#print axioms resCount_bounds
#print axioms count_reverse
#print axioms phaseStarts_period
#print axioms phaseStarts_bounds
#print axioms roomStarts_bounds
#print axioms roomStarts_periods
#print axioms roomStarts_near_fraction
#print axioms startVectors_length
#print axioms roomAll_count
#print axioms roomAll_periods
#print axioms roomAll_bounds
#print axioms near_window_all_iff
#print axioms copy_near_valid_iff
#print axioms copy_near_valid
#print axioms either_near_valid_iff
#print axioms bothGreedy_ok_iff
#print axioms bothGreedy_iff_exists
#print axioms bothSilentGreedy_iff_exists
#print axioms bothTrimmed_valid_iff
#print axioms both_near_valid_iff
#print axioms cascadeTrim_predict
#print axioms cascadeTrim_valid
#print axioms trimmed_recognition
#print axioms node_valid_iff
#print axioms node_valid_trim_of_valid
#print axioms cascade_valid_iff
#print axioms cascadeTrim_valid_of_valid
#print axioms exCell_not_valid
#print axioms exTrim_valid
#print axioms rescue_example
#print axioms rescue_recognition
