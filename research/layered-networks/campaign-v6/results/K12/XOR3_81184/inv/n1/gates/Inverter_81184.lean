import InverterInstanceTiming

/-! The kernel gate of inverter instance 81184 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_81184_K0 : Measures := ⟨(48123 / 100000 : Rat), (488821 / 1000000 : Rat), (970051 / 2000000 : Rat), (7591 / 2000000 : Rat), (27 / 200000 : Rat), (7489 / 125000 : Rat), (351 / 100000 : Rat), (22007 / 1000000 : Rat), (4161 / 1000000 : Rat), (233399 / 250000 : Rat), (511 / 500000 : Rat), (1023 / 1000000 : Rat), (64047 / 125000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_81184_K3 : Measures := ⟨(48123 / 100000 : Rat), (488821 / 1000000 : Rat), (970051 / 2000000 : Rat), (7591 / 2000000 : Rat), (27 / 200000 : Rat), (7489 / 125000 : Rat), (351 / 100000 : Rat), (22007 / 1000000 : Rat), (4161 / 1000000 : Rat), (233399 / 250000 : Rat), (511 / 500000 : Rat), (1023 / 1000000 : Rat), (64047 / 125000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_81184_K0 : check design m_81184_K0 k_K0 timing = true := by decide +kernel

theorem Order_81184_K0 : decide (Order design m_81184_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_81184_K0 : decide (SilenceBefore design m_81184_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_81184_K0 : decide (SilenceAfter design m_81184_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_81184_K0 : decide (FiringBefore design m_81184_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_81184_K0 : decide (FiringAfter design m_81184_K0 k_K0) = true := by decide +kernel
theorem Timing_81184_K0 : decide (Timing design m_81184_K0 timing) = true := by decide +kernel

theorem premises_81184_K0 : Premises design m_81184_K0 k_K0 timing := check_sound check_81184_K0

theorem inverterRead_81184_K0 : InverterRead timing (absentRead m_81184_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81184_K0

theorem check_81184_K3 : check design m_81184_K3 k_K3 timing = true := by decide +kernel

theorem Order_81184_K3 : decide (Order design m_81184_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_81184_K3 : decide (SilenceBefore design m_81184_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_81184_K3 : decide (SilenceAfter design m_81184_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_81184_K3 : decide (FiringBefore design m_81184_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_81184_K3 : decide (FiringAfter design m_81184_K3 k_K3) = true := by decide +kernel
theorem Timing_81184_K3 : decide (Timing design m_81184_K3 timing) = true := by decide +kernel

theorem premises_81184_K3 : Premises design m_81184_K3 k_K3 timing := check_sound check_81184_K3

theorem inverterRead_81184_K3 : InverterRead timing (absentRead m_81184_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81184_K3

theorem StateBound_81184 : decide (StateBound design (427839 / 500000 : Rat) (621933 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
