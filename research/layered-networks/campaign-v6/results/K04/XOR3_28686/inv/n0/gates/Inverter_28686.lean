import InverterInstanceTiming

/-! The kernel gate of inverter instance 28686 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_28686_K0 : Measures := ⟨(48073 / 100000 : Rat), (48871 / 100000 : Rat), (6059 / 12500 : Rat), (399 / 100000 : Rat), (79 / 500000 : Rat), (7309 / 125000 : Rat), (1563 / 500000 : Rat), (4853 / 250000 : Rat), (977 / 62500 : Rat), (195289 / 200000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (258013 / 500000 : Rat), (93 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_28686_K3 : Measures := ⟨(48073 / 100000 : Rat), (48871 / 100000 : Rat), (6059 / 12500 : Rat), (399 / 100000 : Rat), (79 / 500000 : Rat), (7309 / 125000 : Rat), (1563 / 500000 : Rat), (4853 / 250000 : Rat), (977 / 62500 : Rat), (195289 / 200000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (258013 / 500000 : Rat), (23 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_28686_K0 : check design m_28686_K0 k_K0 timing = true := by decide +kernel

theorem Order_28686_K0 : decide (Order design m_28686_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_28686_K0 : decide (SilenceBefore design m_28686_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_28686_K0 : decide (SilenceAfter design m_28686_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_28686_K0 : decide (FiringBefore design m_28686_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_28686_K0 : decide (FiringAfter design m_28686_K0 k_K0) = true := by decide +kernel
theorem Timing_28686_K0 : decide (Timing design m_28686_K0 timing) = true := by decide +kernel

theorem premises_28686_K0 : Premises design m_28686_K0 k_K0 timing := check_sound check_28686_K0

theorem inverterRead_28686_K0 : InverterRead timing (absentRead m_28686_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_28686_K0

theorem check_28686_K3 : check design m_28686_K3 k_K3 timing = true := by decide +kernel

theorem Order_28686_K3 : decide (Order design m_28686_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_28686_K3 : decide (SilenceBefore design m_28686_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_28686_K3 : decide (SilenceAfter design m_28686_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_28686_K3 : decide (FiringBefore design m_28686_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_28686_K3 : decide (FiringAfter design m_28686_K3 k_K3) = true := by decide +kernel
theorem Timing_28686_K3 : decide (Timing design m_28686_K3 timing) = true := by decide +kernel

theorem premises_28686_K3 : Premises design m_28686_K3 k_K3 timing := check_sound check_28686_K3

theorem inverterRead_28686_K3 : InverterRead timing (absentRead m_28686_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_28686_K3

theorem StateBound_28686 : decide (StateBound design (894977 / 1000000 : Rat) (123921 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
