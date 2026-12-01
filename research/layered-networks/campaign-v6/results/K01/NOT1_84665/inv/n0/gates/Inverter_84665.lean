import InverterInstanceTiming

/-! The kernel gate of inverter instance 84665 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_84665_K0 : Measures := ⟨(1502 / 3125 : Rat), (48877 / 100000 : Rat), (96941 / 200000 : Rat), (813 / 200000 : Rat), (157 / 1000000 : Rat), (40569 / 1000000 : Rat), (4277 / 1000000 : Rat), (2009 / 250000 : Rat), (11643 / 1000000 : Rat), (466179 / 500000 : Rat), (103 / 100000 : Rat), (1031 / 1000000 : Rat), (520373 / 1000000 : Rat), (97 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_84665_K3 : Measures := ⟨(1502 / 3125 : Rat), (48877 / 100000 : Rat), (96941 / 200000 : Rat), (813 / 200000 : Rat), (157 / 1000000 : Rat), (40569 / 1000000 : Rat), (4277 / 1000000 : Rat), (2009 / 250000 : Rat), (11643 / 1000000 : Rat), (466179 / 500000 : Rat), (103 / 100000 : Rat), (1031 / 1000000 : Rat), (520373 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_84665_K0 : check design m_84665_K0 k_K0 timing = true := by decide +kernel

theorem Order_84665_K0 : decide (Order design m_84665_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_84665_K0 : decide (SilenceBefore design m_84665_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_84665_K0 : decide (SilenceAfter design m_84665_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_84665_K0 : decide (FiringBefore design m_84665_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_84665_K0 : decide (FiringAfter design m_84665_K0 k_K0) = true := by decide +kernel
theorem Timing_84665_K0 : decide (Timing design m_84665_K0 timing) = true := by decide +kernel

theorem premises_84665_K0 : Premises design m_84665_K0 k_K0 timing := check_sound check_84665_K0

theorem inverterRead_84665_K0 : InverterRead timing (absentRead m_84665_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_84665_K0

theorem check_84665_K3 : check design m_84665_K3 k_K3 timing = true := by decide +kernel

theorem Order_84665_K3 : decide (Order design m_84665_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_84665_K3 : decide (SilenceBefore design m_84665_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_84665_K3 : decide (SilenceAfter design m_84665_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_84665_K3 : decide (FiringBefore design m_84665_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_84665_K3 : decide (FiringAfter design m_84665_K3 k_K3) = true := by decide +kernel
theorem Timing_84665_K3 : decide (Timing design m_84665_K3 timing) = true := by decide +kernel

theorem premises_84665_K3 : Premises design m_84665_K3 k_K3 timing := check_sound check_84665_K3

theorem inverterRead_84665_K3 : InverterRead timing (absentRead m_84665_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_84665_K3

theorem StateBound_84665 : decide (StateBound design (854601 / 1000000 : Rat) (121073 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
