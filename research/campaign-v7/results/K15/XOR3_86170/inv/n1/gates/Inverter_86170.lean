import InverterInstanceTiming

/-! The kernel gate of inverter instance 86170 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_86170_K0 : Measures := ⟨(9609 / 20000 : Rat), (48877 / 100000 : Rat), (48461 / 100000 : Rat), (13 / 3125 : Rat), (151 / 1000000 : Rat), (9679 / 250000 : Rat), (4503 / 1000000 : Rat), (16983 / 1000000 : Rat), (8491 / 500000 : Rat), (23431 / 25000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (519919 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_86170_K3 : Measures := ⟨(9609 / 20000 : Rat), (48877 / 100000 : Rat), (48461 / 100000 : Rat), (13 / 3125 : Rat), (151 / 1000000 : Rat), (9679 / 250000 : Rat), (4503 / 1000000 : Rat), (16983 / 1000000 : Rat), (8491 / 500000 : Rat), (23431 / 25000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (519919 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_86170_K0 : check design m_86170_K0 k_K0 timing = true := by decide +kernel

theorem Order_86170_K0 : decide (Order design m_86170_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_86170_K0 : decide (SilenceBefore design m_86170_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_86170_K0 : decide (SilenceAfter design m_86170_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_86170_K0 : decide (FiringBefore design m_86170_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_86170_K0 : decide (FiringAfter design m_86170_K0 k_K0) = true := by decide +kernel
theorem Timing_86170_K0 : decide (Timing design m_86170_K0 timing) = true := by decide +kernel

theorem premises_86170_K0 : Premises design m_86170_K0 k_K0 timing := check_sound check_86170_K0

theorem inverterRead_86170_K0 : InverterRead timing (absentRead m_86170_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_86170_K0

theorem check_86170_K3 : check design m_86170_K3 k_K3 timing = true := by decide +kernel

theorem Order_86170_K3 : decide (Order design m_86170_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_86170_K3 : decide (SilenceBefore design m_86170_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_86170_K3 : decide (SilenceAfter design m_86170_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_86170_K3 : decide (FiringBefore design m_86170_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_86170_K3 : decide (FiringAfter design m_86170_K3 k_K3) = true := by decide +kernel
theorem Timing_86170_K3 : decide (Timing design m_86170_K3 timing) = true := by decide +kernel

theorem premises_86170_K3 : Premises design m_86170_K3 k_K3 timing := check_sound check_86170_K3

theorem inverterRead_86170_K3 : InverterRead timing (absentRead m_86170_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_86170_K3

theorem StateBound_86170 : decide (StateBound design (859101 / 1000000 : Rat) (9761 / 8000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
