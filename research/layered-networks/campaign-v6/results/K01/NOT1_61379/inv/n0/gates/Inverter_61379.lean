import InverterInstanceTiming

/-! The kernel gate of inverter instance 61379 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_61379_K0 : Measures := ⟨(9617 / 20000 : Rat), (48877 / 100000 : Rat), (48481 / 100000 : Rat), (99 / 25000 : Rat), (43 / 250000 : Rat), (2537 / 50000 : Rat), (471 / 250000 : Rat), (8819 / 1000000 : Rat), (3629 / 250000 : Rat), (14857 / 15625 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (258419 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_61379_K3 : Measures := ⟨(9617 / 20000 : Rat), (48877 / 100000 : Rat), (48481 / 100000 : Rat), (99 / 25000 : Rat), (43 / 250000 : Rat), (2537 / 50000 : Rat), (471 / 250000 : Rat), (8819 / 1000000 : Rat), (3629 / 250000 : Rat), (14857 / 15625 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (258419 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_61379_K0 : check design m_61379_K0 k_K0 timing = true := by decide +kernel

theorem Order_61379_K0 : decide (Order design m_61379_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_61379_K0 : decide (SilenceBefore design m_61379_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_61379_K0 : decide (SilenceAfter design m_61379_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_61379_K0 : decide (FiringBefore design m_61379_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_61379_K0 : decide (FiringAfter design m_61379_K0 k_K0) = true := by decide +kernel
theorem Timing_61379_K0 : decide (Timing design m_61379_K0 timing) = true := by decide +kernel

theorem premises_61379_K0 : Premises design m_61379_K0 k_K0 timing := check_sound check_61379_K0

theorem inverterRead_61379_K0 : InverterRead timing (absentRead m_61379_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_61379_K0

theorem check_61379_K3 : check design m_61379_K3 k_K3 timing = true := by decide +kernel

theorem Order_61379_K3 : decide (Order design m_61379_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_61379_K3 : decide (SilenceBefore design m_61379_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_61379_K3 : decide (SilenceAfter design m_61379_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_61379_K3 : decide (FiringBefore design m_61379_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_61379_K3 : decide (FiringAfter design m_61379_K3 k_K3) = true := by decide +kernel
theorem Timing_61379_K3 : decide (Timing design m_61379_K3 timing) = true := by decide +kernel

theorem premises_61379_K3 : Premises design m_61379_K3 k_K3 timing := check_sound check_61379_K3

theorem inverterRead_61379_K3 : InverterRead timing (absentRead m_61379_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_61379_K3

theorem StateBound_61379 : decide (StateBound design (871609 / 1000000 : Rat) (616699 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
