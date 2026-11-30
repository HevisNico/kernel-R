import InverterInstanceTiming

/-! The kernel gate of inverter instance 98814 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_98814_K0 : Measures := ⟨(48099 / 100000 : Rat), (48881 / 100000 : Rat), (4849 / 10000 : Rat), (391 / 100000 : Rat), (141 / 1000000 : Rat), (29319 / 500000 : Rat), (537 / 125000 : Rat), (19053 / 1000000 : Rat), (3053 / 200000 : Rat), (934189 / 1000000 : Rat), (509 / 500000 : Rat), (1019 / 1000000 : Rat), (129013 / 250000 : Rat), (93 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_98814_K3 : Measures := ⟨(48099 / 100000 : Rat), (48881 / 100000 : Rat), (4849 / 10000 : Rat), (391 / 100000 : Rat), (141 / 1000000 : Rat), (29319 / 500000 : Rat), (537 / 125000 : Rat), (19053 / 1000000 : Rat), (3053 / 200000 : Rat), (934189 / 1000000 : Rat), (509 / 500000 : Rat), (1019 / 1000000 : Rat), (129013 / 250000 : Rat), (37 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_98814_K0 : check design m_98814_K0 k_K0 timing = true := by decide +kernel

theorem Order_98814_K0 : decide (Order design m_98814_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_98814_K0 : decide (SilenceBefore design m_98814_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_98814_K0 : decide (SilenceAfter design m_98814_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_98814_K0 : decide (FiringBefore design m_98814_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_98814_K0 : decide (FiringAfter design m_98814_K0 k_K0) = true := by decide +kernel
theorem Timing_98814_K0 : decide (Timing design m_98814_K0 timing) = true := by decide +kernel

theorem premises_98814_K0 : Premises design m_98814_K0 k_K0 timing := check_sound check_98814_K0

theorem inverterRead_98814_K0 : InverterRead timing (absentRead m_98814_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98814_K0

theorem check_98814_K3 : check design m_98814_K3 k_K3 timing = true := by decide +kernel

theorem Order_98814_K3 : decide (Order design m_98814_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_98814_K3 : decide (SilenceBefore design m_98814_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_98814_K3 : decide (SilenceAfter design m_98814_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_98814_K3 : decide (FiringBefore design m_98814_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_98814_K3 : decide (FiringAfter design m_98814_K3 k_K3) = true := by decide +kernel
theorem Timing_98814_K3 : decide (Timing design m_98814_K3 timing) = true := by decide +kernel

theorem premises_98814_K3 : Premises design m_98814_K3 k_K3 timing := check_sound check_98814_K3

theorem inverterRead_98814_K3 : InverterRead timing (absentRead m_98814_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98814_K3

theorem StateBound_98814 : decide (StateBound design (171253 / 200000 : Rat) (1238891 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
