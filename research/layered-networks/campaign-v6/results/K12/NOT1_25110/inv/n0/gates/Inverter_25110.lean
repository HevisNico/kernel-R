import InverterInstanceTiming

/-! The kernel gate of inverter instance 25110 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_25110_K0 : Measures := ⟨(24029 / 50000 : Rat), (24437 / 50000 : Rat), (24233 / 50000 : Rat), (51 / 12500 : Rat), (71 / 500000 : Rat), (24861 / 500000 : Rat), (649 / 250000 : Rat), (19029 / 1000000 : Rat), (797 / 62500 : Rat), (949503 / 1000000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (129013 / 250000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_25110_K3 : Measures := ⟨(24029 / 50000 : Rat), (24437 / 50000 : Rat), (24233 / 50000 : Rat), (51 / 12500 : Rat), (71 / 500000 : Rat), (24861 / 500000 : Rat), (649 / 250000 : Rat), (19029 / 1000000 : Rat), (797 / 62500 : Rat), (949503 / 1000000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (129013 / 250000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_25110_K0 : check design m_25110_K0 k_K0 timing = true := by decide +kernel

theorem Order_25110_K0 : decide (Order design m_25110_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_25110_K0 : decide (SilenceBefore design m_25110_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_25110_K0 : decide (SilenceAfter design m_25110_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_25110_K0 : decide (FiringBefore design m_25110_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_25110_K0 : decide (FiringAfter design m_25110_K0 k_K0) = true := by decide +kernel
theorem Timing_25110_K0 : decide (Timing design m_25110_K0 timing) = true := by decide +kernel

theorem premises_25110_K0 : Premises design m_25110_K0 k_K0 timing := check_sound check_25110_K0

theorem inverterRead_25110_K0 : InverterRead timing (absentRead m_25110_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_25110_K0

theorem check_25110_K3 : check design m_25110_K3 k_K3 timing = true := by decide +kernel

theorem Order_25110_K3 : decide (Order design m_25110_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_25110_K3 : decide (SilenceBefore design m_25110_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_25110_K3 : decide (SilenceAfter design m_25110_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_25110_K3 : decide (FiringBefore design m_25110_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_25110_K3 : decide (FiringAfter design m_25110_K3 k_K3) = true := by decide +kernel
theorem Timing_25110_K3 : decide (Timing design m_25110_K3 timing) = true := by decide +kernel

theorem premises_25110_K3 : Premises design m_25110_K3 k_K3 timing := check_sound check_25110_K3

theorem inverterRead_25110_K3 : InverterRead timing (absentRead m_25110_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_25110_K3

theorem StateBound_25110 : decide (StateBound design (108793 / 125000 : Rat) (18752 / 15625 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
