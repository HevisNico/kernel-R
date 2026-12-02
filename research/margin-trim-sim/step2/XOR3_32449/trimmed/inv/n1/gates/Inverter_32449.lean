import InverterInstanceTiming

/-! The kernel gate of inverter instance 32449 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_32449_K0 : Measures := ⟨(48057 / 100000 : Rat), (24439 / 50000 : Rat), (19387 / 40000 : Rat), (821 / 200000 : Rat), (17 / 100000 : Rat), (2497 / 50000 : Rat), (4527 / 1000000 : Rat), (2481 / 250000 : Rat), (5923 / 1000000 : Rat), (183069 / 200000 : Rat), (16 / 15625 : Rat), (41 / 40000 : Rat), (518737 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_32449_K3 : Measures := ⟨(48057 / 100000 : Rat), (24439 / 50000 : Rat), (19387 / 40000 : Rat), (821 / 200000 : Rat), (17 / 100000 : Rat), (2497 / 50000 : Rat), (4527 / 1000000 : Rat), (2481 / 250000 : Rat), (5923 / 1000000 : Rat), (183069 / 200000 : Rat), (16 / 15625 : Rat), (41 / 40000 : Rat), (518737 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_32449_K0 : check design m_32449_K0 k_K0 timing = true := by decide +kernel

theorem Order_32449_K0 : decide (Order design m_32449_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_32449_K0 : decide (SilenceBefore design m_32449_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_32449_K0 : decide (SilenceAfter design m_32449_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_32449_K0 : decide (FiringBefore design m_32449_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_32449_K0 : decide (FiringAfter design m_32449_K0 k_K0) = true := by decide +kernel
theorem Timing_32449_K0 : decide (Timing design m_32449_K0 timing) = true := by decide +kernel

theorem premises_32449_K0 : Premises design m_32449_K0 k_K0 timing := check_sound check_32449_K0

theorem inverterRead_32449_K0 : InverterRead timing (absentRead m_32449_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_32449_K0

theorem check_32449_K3 : check design m_32449_K3 k_K3 timing = true := by decide +kernel

theorem Order_32449_K3 : decide (Order design m_32449_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_32449_K3 : decide (SilenceBefore design m_32449_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_32449_K3 : decide (SilenceAfter design m_32449_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_32449_K3 : decide (FiringBefore design m_32449_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_32449_K3 : decide (FiringAfter design m_32449_K3 k_K3) = true := by decide +kernel
theorem Timing_32449_K3 : decide (Timing design m_32449_K3 timing) = true := by decide +kernel

theorem premises_32449_K3 : Premises design m_32449_K3 k_K3 timing := check_sound check_32449_K3

theorem inverterRead_32449_K3 : InverterRead timing (absentRead m_32449_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_32449_K3

theorem StateBound_32449 : decide (StateBound design (419547 / 500000 : Rat) (1211557 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
