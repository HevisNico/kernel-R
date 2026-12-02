import SelfTrim
import SelfTrimCell
import SelfTrimRound

/-! Axiom audit of the guarded self-trim study. Every constant declared in the
study modules may use only `propext`, `Classical.choice` and `Quot.sound`. -/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
  let modules := #[`SelfTrim, `SelfTrimCell, `SelfTrimRound]
  for (name, info) in env.constants.toList do
    if let some idx := env.getModuleIdxFor? name then
      unless modules.contains env.header.moduleNames[idx.toNat]! do continue
      if info.isAxiom then throwError "Unexpected self-trim axiom {name}"
      for ax in ← collectAxioms name do
        unless allowed.contains ax do throwError "Unexpected axiom {ax} in {name}"

open LearnedCoincidence.SelfTrim

#print axioms ladder_measure
#print axioms bisect_measure
#print axioms fracWrite_eq_trim
#print axioms copy_maskWrite
#print axioms either_maskWrite
#print axioms both_maskWrite
#print axioms portWrites_eq_trim
#print axioms selfShift_eq
#print axioms self_trim_spec
#print axioms band_iff
#print axioms band_window_iff
#print axioms self_room_iff
#print axioms self_room_exists_iff
#print axioms selfPhase_near
#print axioms selfShift_add_steps
#print axioms trimShift_climb
#print axioms band_split
#print axioms band_near_iff
#print axioms self_copy_valid_iff
#print axioms self_copy_near_valid_iff
#print axioms self_either_valid_iff
#print axioms selfBoth_eq
#print axioms self_both_valid_iff
#print axioms self_both_near_valid_iff
#print axioms self_both_group_spec
#print axioms self_both_group_valid_iff
#print axioms self_both_group_window
#print axioms self_group_room
#print axioms self_roomAll_count
#print axioms phaseOf_write_le
#print axioms phaseOf_write_ge
#print axioms selfPhaseOf
#print axioms rule_phase
#print axioms rule_room
#print axioms rules_no_tiny
#print axioms skip_phase
#print axioms raise_phase
#print axioms near_phase
#print axioms skip_top
#print axioms skip_bottom
#print axioms skip_room_iff
#print axioms skip_copy_valid
#print axioms skip_roomAll_count
#print axioms target_maxWrites_iff
