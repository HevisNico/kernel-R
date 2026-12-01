import InverterInstanceTiming

/-! The kernel gate of inverter instance 16633 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_16633_K0 : Measures := ⟨(24037 / 50000 : Rat), (488821 / 1000000 : Rat), (969561 / 2000000 : Rat), (8081 / 2000000 : Rat), (167 / 1000000 : Rat), (43739 / 1000000 : Rat), (2287 / 500000 : Rat), (2773 / 125000 : Rat), (7479 / 1000000 : Rat), (452829 / 500000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (520081 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_16633_K3 : Measures := ⟨(24037 / 50000 : Rat), (488821 / 1000000 : Rat), (969561 / 2000000 : Rat), (8081 / 2000000 : Rat), (167 / 1000000 : Rat), (43739 / 1000000 : Rat), (2287 / 500000 : Rat), (2773 / 125000 : Rat), (7479 / 1000000 : Rat), (452829 / 500000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (520081 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_16633_K0 : check design m_16633_K0 k_K0 timing = true := by decide +kernel

theorem Order_16633_K0 : decide (Order design m_16633_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_16633_K0 : decide (SilenceBefore design m_16633_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_16633_K0 : decide (SilenceAfter design m_16633_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_16633_K0 : decide (FiringBefore design m_16633_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_16633_K0 : decide (FiringAfter design m_16633_K0 k_K0) = true := by decide +kernel
theorem Timing_16633_K0 : decide (Timing design m_16633_K0 timing) = true := by decide +kernel

theorem premises_16633_K0 : Premises design m_16633_K0 k_K0 timing := check_sound check_16633_K0

theorem inverterRead_16633_K0 : InverterRead timing (absentRead m_16633_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_16633_K0

theorem check_16633_K3 : check design m_16633_K3 k_K3 timing = true := by decide +kernel

theorem Order_16633_K3 : decide (Order design m_16633_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_16633_K3 : decide (SilenceBefore design m_16633_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_16633_K3 : decide (SilenceAfter design m_16633_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_16633_K3 : decide (FiringBefore design m_16633_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_16633_K3 : decide (FiringAfter design m_16633_K3 k_K3) = true := by decide +kernel
theorem Timing_16633_K3 : decide (Timing design m_16633_K3 timing) = true := by decide +kernel

theorem premises_16633_K3 : Premises design m_16633_K3 k_K3 timing := check_sound check_16633_K3

theorem inverterRead_16633_K3 : InverterRead timing (absentRead m_16633_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_16633_K3

theorem StateBound_16633 : decide (StateBound design (166011 / 200000 : Rat) (603379 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
