import OrderBridge
import OrderSufficiency
import OrderHidden
import OrderTwoPort
import OrderLocation
import OrderKey
import OrderRigidity
import OrderDamage
import OrderOTM

/-! Axiom audit: every listed theorem must depend only on
`propext`, `Classical.choice` and `Quot.sound` (no `sorryAx`). -/
#print axioms OrderNecessity.Net.final_eq_formula
#print axioms OrderNecessity.Net.final_value
#print axioms OrderNecessity.Net.fair_run_converges
#print axioms OrderNecessity.Net.fair_final_unique
#print axioms OrderNecessity.Net.order_trace_needs_competition
#print axioms OrderNecessity.Bridge.stop_eq
#print axioms OrderNecessity.Bridge.run_eq
#print axioms OrderNecessity.Bridge.run_fires
#print axioms OrderNecessity.Bridge.observed_eq
#print axioms OrderNecessity.Bridge.final_is_stop
#print axioms OrderNecessity.Hidden.fires_of_final
#print axioms OrderNecessity.Hidden.final_behaviour_eq
#print axioms OrderNecessity.Hidden.reachable_finals_behave_alike
#print axioms OrderNecessity.Hidden.behaviour_hides_history
#print axioms OrderNecessity.Hidden.hidden_memory_needs_competition
#print axioms OrderNecessity.Hidden.Example.example_hidden
#print axioms OrderNecessity.Offsets.GNet.final_eq_formula
#print axioms OrderNecessity.Offsets.GNet.final_value
#print axioms OrderNecessity.Offsets.GNet.fair_run_converges
#print axioms OrderNecessity.Offsets.GNet.fair_final_unique
#print axioms OrderNecessity.Offsets.GNet.order_trace_needs_competition
#print axioms OrderNecessity.Offsets.thresholdNet_kStop
#print axioms OrderNecessity.BridgeOffsets.kStop_cellNet
#print axioms OrderNecessity.BridgeOffsets.stop_eq_closed
#print axioms OrderNecessity.BridgeOffsets.run_eq
#print axioms OrderNecessity.BridgeOffsets.run_fires
#print axioms OrderNecessity.BridgeOffsets.observed_eq
#print axioms OrderNecessity.BridgeOffsets.trained_observed
#print axioms OrderNecessity.BridgeOffsets.final_is_stop
#print axioms OrderNecessity.BridgeOffsets.cell_noCompetition
#print axioms OrderNecessity.BridgeOffsets.cell_final_is_expected
#print axioms OrderNecessity.BridgeOffsets.cell_fair_run
#print axioms OrderNecessity.BridgeOffsets.cascade_node_final
#print axioms OrderNecessity.TwoPort.lemmaN_F
#print axioms OrderNecessity.TwoPort.lemmaN_R
#print axioms OrderNecessity.TwoPort.lemmaN_differ
#print axioms OrderNecessity.TwoPort.lemmaN_competition
#print axioms OrderNecessity.TwoPort.lemmaA_final
#print axioms OrderNecessity.TwoPort.lemmaA_fair
#print axioms OrderNecessity.TwoPort.cell_mono2
#print axioms OrderNecessity.TwoPort.threshold_mono2
#print axioms OrderNecessity.TwoPort.threshold_stops
#print axioms OrderNecessity.Net.final_unique_of_locallyConfluent
#print axioms OrderNecessity.Net.final_unique_of_commute
#print axioms OrderNecessity.Net.fair_final_unique_of_commute
#print axioms OrderNecessity.Net.final_eq_anchoredFormula
#print axioms OrderNecessity.Net.anchored_final_value
#print axioms OrderNecessity.Net.final_unique_of_anchoredCompetition
#print axioms OrderNecessity.Net.anchoredCompetition_of_noCompetition
#print axioms OrderNecessity.Net.final_eq_anchoredFormula_of_noCompetition
#print axioms OrderNecessity.Net.formula_eq_anchoredFormula
#print axioms OrderNecessity.Cell.final_eq_formula
#print axioms OrderNecessity.Cell.final_unique
#print axioms OrderNecessity.Cell.two_finals
#print axioms OrderNecessity.Cell.two_lessons_unique_iff
#print axioms OrderNecessity.Cell.example_unique_final
#print axioms OrderNecessity.Cell.example_competition_anchored
#print axioms OrderNecessity.Location.fires_of_final_loc
#print axioms OrderNecessity.Location.pulsed_sub_final
#print axioms OrderNecessity.Location.final_pulsed_eq
#print axioms OrderNecessity.Location.transient_eq_final
#print axioms OrderNecessity.Location.location
#print axioms OrderNecessity.Location.location_value
#print axioms OrderNecessity.Location.location_eq
#print axioms OrderNecessity.Location.fair_location
#print axioms OrderNecessity.Location.diffCells_subset_flagged
#print axioms OrderNecessity.Location.structural_not_flagged
#print axioms OrderNecessity.Location.flagged_planFlagged
#print axioms OrderNecessity.Location.diffCells_subset_planFlagged
#print axioms OrderNecessity.Location.location_of_structural
#print axioms OrderNecessity.OrderKey.X_reach
#print axioms OrderNecessity.OrderKey.Y_reach
#print axioms OrderNecessity.OrderKey.X_final
#print axioms OrderNecessity.OrderKey.Y_final
#print axioms OrderNecessity.OrderKey.X_ne_Y_iff
#print axioms OrderNecessity.OrderKey.reach_iff
#print axioms OrderNecessity.OrderKey.finals_iff
#print axioms OrderNecessity.OrderKey.stepX
#print axioms OrderNecessity.OrderKey.stepX_eq_Y_iff
#print axioms OrderNecessity.OrderKey.key_works
#print axioms OrderNecessity.OrderKey.only_keys
#print axioms OrderNecessity.OrderKey.only_keys_sat
#print axioms OrderNecessity.OrderKey.run_ne_of_lt
#print axioms OrderNecessity.OrderKey.tamper
#print axioms OrderNecessity.OrderKey.tamper_forever
#print axioms OrderNecessity.OrderKey.lie_iff_sat
#print axioms OrderNecessity.OrderKey.recover_X_iff
#print axioms OrderNecessity.OrderKey.reach_Y_after
#print axioms OrderNecessity.Rigidity.fires_of_silentRead
#print axioms OrderNecessity.Rigidity.rigid
#print axioms OrderNecessity.Rigidity.fires_rigid
#print axioms OrderNecessity.Rigidity.pulsed_rigid
#print axioms OrderNecessity.Rigidity.trace_eq
#print axioms OrderNecessity.Rigidity.traces_eq
#print axioms OrderNecessity.Rigidity.no_silent_probe_distinguishes
#print axioms OrderNecessity.Rigidity.adaptive_eq
#print axioms OrderNecessity.Rigidity.history_eq_map
#print axioms OrderNecessity.Rigidity.adaptive_is_fixed
#print axioms OrderNecessity.Damage.mem_writers_iff_changes
#print axioms OrderNecessity.Damage.writers_eq_empty_iff
#print axioms OrderNecessity.Damage.fires_damage
#print axioms OrderNecessity.Damage.rigid_of_writers_eq
#print axioms OrderNecessity.Damage.trace_eq_of_writers_eq
#print axioms OrderNecessity.Damage.trace_factors
#print axioms OrderNecessity.Damage.card_traces_le
#print axioms OrderNecessity.Damage.fires_of_silentRead'
#print axioms OrderNecessity.OrderOTM.step_st
#print axioms OrderNecessity.OrderOTM.step_init
#print axioms OrderNecessity.OrderOTM.step_empty
#print axioms OrderNecessity.OrderOTM.erased_step
#print axioms OrderNecessity.OrderOTM.balanced
#print axioms OrderNecessity.OrderOTM.obs_st
#print axioms OrderNecessity.OrderOTM.honest
#print axioms OrderNecessity.OrderOTM.obs_single
#print axioms OrderNecessity.OrderOTM.obs_both
#print axioms OrderNecessity.OrderOTM.one_time
