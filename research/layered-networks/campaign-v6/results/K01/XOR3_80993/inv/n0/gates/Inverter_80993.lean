import InverterInstanceTiming

/-! The kernel gate of inverter instance 80993 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_80993_K0 : Measures := ⟨(48029 / 100000 : Rat), (48869 / 100000 : Rat), (48449 / 100000 : Rat), (21 / 5000 : Rat), (69 / 500000 : Rat), (2337 / 62500 : Rat), (553 / 200000 : Rat), (549 / 40000 : Rat), (477 / 500000 : Rat), (60901 / 62500 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (129429 / 250000 : Rat), (49 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_80993_K3 : Measures := ⟨(48029 / 100000 : Rat), (48869 / 100000 : Rat), (48449 / 100000 : Rat), (21 / 5000 : Rat), (69 / 500000 : Rat), (2337 / 62500 : Rat), (553 / 200000 : Rat), (549 / 40000 : Rat), (477 / 500000 : Rat), (60901 / 62500 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (129429 / 250000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_80993_K0 : check design m_80993_K0 k_K0 timing = true := by decide +kernel

theorem Order_80993_K0 : decide (Order design m_80993_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_80993_K0 : decide (SilenceBefore design m_80993_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_80993_K0 : decide (SilenceAfter design m_80993_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_80993_K0 : decide (FiringBefore design m_80993_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_80993_K0 : decide (FiringAfter design m_80993_K0 k_K0) = true := by decide +kernel
theorem Timing_80993_K0 : decide (Timing design m_80993_K0 timing) = true := by decide +kernel

theorem premises_80993_K0 : Premises design m_80993_K0 k_K0 timing := check_sound check_80993_K0

theorem inverterRead_80993_K0 : InverterRead timing (absentRead m_80993_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_80993_K0

theorem check_80993_K3 : check design m_80993_K3 k_K3 timing = true := by decide +kernel

theorem Order_80993_K3 : decide (Order design m_80993_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_80993_K3 : decide (SilenceBefore design m_80993_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_80993_K3 : decide (SilenceAfter design m_80993_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_80993_K3 : decide (FiringBefore design m_80993_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_80993_K3 : decide (FiringAfter design m_80993_K3 k_K3) = true := by decide +kernel
theorem Timing_80993_K3 : decide (Timing design m_80993_K3 timing) = true := by decide +kernel

theorem premises_80993_K3 : Premises design m_80993_K3 k_K3 timing := check_sound check_80993_K3

theorem inverterRead_80993_K3 : InverterRead timing (absentRead m_80993_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_80993_K3

theorem StateBound_80993 : decide (StateBound design (223297 / 250000 : Rat) (604983 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
