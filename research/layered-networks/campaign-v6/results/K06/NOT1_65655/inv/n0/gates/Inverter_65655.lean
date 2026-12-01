import InverterInstanceTiming

/-! The kernel gate of inverter instance 65655 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_65655_K0 : Measures := ⟨(12013 / 25000 : Rat), (391 / 800 : Rat), (96927 / 200000 : Rat), (823 / 200000 : Rat), (79 / 500000 : Rat), (44453 / 1000000 : Rat), (159 / 62500 : Rat), (663 / 125000 : Rat), (247 / 250000 : Rat), (62813 / 62500 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (517159 / 1000000 : Rat), (49 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_65655_K3 : Measures := ⟨(12013 / 25000 : Rat), (391 / 800 : Rat), (96927 / 200000 : Rat), (823 / 200000 : Rat), (79 / 500000 : Rat), (44453 / 1000000 : Rat), (159 / 62500 : Rat), (663 / 125000 : Rat), (247 / 250000 : Rat), (62813 / 62500 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (517159 / 1000000 : Rat), (39 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_65655_K0 : check design m_65655_K0 k_K0 timing = true := by decide +kernel

theorem Order_65655_K0 : decide (Order design m_65655_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_65655_K0 : decide (SilenceBefore design m_65655_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_65655_K0 : decide (SilenceAfter design m_65655_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_65655_K0 : decide (FiringBefore design m_65655_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_65655_K0 : decide (FiringAfter design m_65655_K0 k_K0) = true := by decide +kernel
theorem Timing_65655_K0 : decide (Timing design m_65655_K0 timing) = true := by decide +kernel

theorem premises_65655_K0 : Premises design m_65655_K0 k_K0 timing := check_sound check_65655_K0

theorem inverterRead_65655_K0 : InverterRead timing (absentRead m_65655_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_65655_K0

theorem check_65655_K3 : check design m_65655_K3 k_K3 timing = true := by decide +kernel

theorem Order_65655_K3 : decide (Order design m_65655_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_65655_K3 : decide (SilenceBefore design m_65655_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_65655_K3 : decide (SilenceAfter design m_65655_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_65655_K3 : decide (FiringBefore design m_65655_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_65655_K3 : decide (FiringAfter design m_65655_K3 k_K3) = true := by decide +kernel
theorem Timing_65655_K3 : decide (Timing design m_65655_K3 timing) = true := by decide +kernel

theorem premises_65655_K3 : Premises design m_65655_K3 k_K3 timing := check_sound check_65655_K3

theorem inverterRead_65655_K3 : InverterRead timing (absentRead m_65655_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_65655_K3

theorem StateBound_65655 : decide (StateBound design (920863 / 1000000 : Rat) (60517 / 50000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
