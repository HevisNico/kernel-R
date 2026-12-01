import InverterInstanceTiming

/-! The kernel gate of inverter instance 77665 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_77665_K0 : Measures := ⟨(481319 / 1000000 : Rat), (12219 / 25000 : Rat), (970079 / 2000000 : Rat), (7441 / 2000000 : Rat), (31 / 200000 : Rat), (61841 / 1000000 : Rat), (2077 / 500000 : Rat), (18731 / 1000000 : Rat), (1891 / 1000000 : Rat), (949167 / 1000000 : Rat), (127 / 125000 : Rat), (1017 / 1000000 : Rat), (510463 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_77665_K3 : Measures := ⟨(481319 / 1000000 : Rat), (12219 / 25000 : Rat), (970079 / 2000000 : Rat), (7441 / 2000000 : Rat), (31 / 200000 : Rat), (61841 / 1000000 : Rat), (2077 / 500000 : Rat), (18731 / 1000000 : Rat), (1891 / 1000000 : Rat), (949167 / 1000000 : Rat), (127 / 125000 : Rat), (1017 / 1000000 : Rat), (510463 / 1000000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_77665_K0 : check design m_77665_K0 k_K0 timing = true := by decide +kernel

theorem Order_77665_K0 : decide (Order design m_77665_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_77665_K0 : decide (SilenceBefore design m_77665_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_77665_K0 : decide (SilenceAfter design m_77665_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_77665_K0 : decide (FiringBefore design m_77665_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_77665_K0 : decide (FiringAfter design m_77665_K0 k_K0) = true := by decide +kernel
theorem Timing_77665_K0 : decide (Timing design m_77665_K0 timing) = true := by decide +kernel

theorem premises_77665_K0 : Premises design m_77665_K0 k_K0 timing := check_sound check_77665_K0

theorem inverterRead_77665_K0 : InverterRead timing (absentRead m_77665_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_77665_K0

theorem check_77665_K3 : check design m_77665_K3 k_K3 timing = true := by decide +kernel

theorem Order_77665_K3 : decide (Order design m_77665_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_77665_K3 : decide (SilenceBefore design m_77665_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_77665_K3 : decide (SilenceAfter design m_77665_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_77665_K3 : decide (FiringBefore design m_77665_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_77665_K3 : decide (FiringAfter design m_77665_K3 k_K3) = true := by decide +kernel
theorem Timing_77665_K3 : decide (Timing design m_77665_K3 timing) = true := by decide +kernel

theorem premises_77665_K3 : Premises design m_77665_K3 k_K3 timing := check_sound check_77665_K3

theorem inverterRead_77665_K3 : InverterRead timing (absentRead m_77665_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_77665_K3

theorem StateBound_77665 : decide (StateBound design (434997 / 500000 : Rat) (1245869 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
