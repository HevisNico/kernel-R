import InverterInstanceTiming

/-! The kernel gate of inverter instance 18167 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_18167_K0 : Measures := ⟨(48057 / 100000 : Rat), (488821 / 1000000 : Rat), (969391 / 2000000 : Rat), (8251 / 2000000 : Rat), (83 / 500000 : Rat), (50859 / 1000000 : Rat), (4071 / 1000000 : Rat), (9759 / 1000000 : Rat), (4623 / 250000 : Rat), (230291 / 250000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (25969 / 50000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_18167_K3 : Measures := ⟨(48057 / 100000 : Rat), (488821 / 1000000 : Rat), (969391 / 2000000 : Rat), (8251 / 2000000 : Rat), (83 / 500000 : Rat), (50859 / 1000000 : Rat), (4071 / 1000000 : Rat), (9759 / 1000000 : Rat), (4623 / 250000 : Rat), (230291 / 250000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (25969 / 50000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_18167_K0 : check design m_18167_K0 k_K0 timing = true := by decide +kernel

theorem Order_18167_K0 : decide (Order design m_18167_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_18167_K0 : decide (SilenceBefore design m_18167_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_18167_K0 : decide (SilenceAfter design m_18167_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_18167_K0 : decide (FiringBefore design m_18167_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_18167_K0 : decide (FiringAfter design m_18167_K0 k_K0) = true := by decide +kernel
theorem Timing_18167_K0 : decide (Timing design m_18167_K0 timing) = true := by decide +kernel

theorem premises_18167_K0 : Premises design m_18167_K0 k_K0 timing := check_sound check_18167_K0

theorem inverterRead_18167_K0 : InverterRead timing (absentRead m_18167_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_18167_K0

theorem check_18167_K3 : check design m_18167_K3 k_K3 timing = true := by decide +kernel

theorem Order_18167_K3 : decide (Order design m_18167_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_18167_K3 : decide (SilenceBefore design m_18167_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_18167_K3 : decide (SilenceAfter design m_18167_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_18167_K3 : decide (FiringBefore design m_18167_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_18167_K3 : decide (FiringAfter design m_18167_K3 k_K3) = true := by decide +kernel
theorem Timing_18167_K3 : decide (Timing design m_18167_K3 timing) = true := by decide +kernel

theorem premises_18167_K3 : Premises design m_18167_K3 k_K3 timing := check_sound check_18167_K3

theorem inverterRead_18167_K3 : InverterRead timing (absentRead m_18167_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_18167_K3

theorem StateBound_18167 : decide (StateBound design (168871 / 200000 : Rat) (612627 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
