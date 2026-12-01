import InverterInstanceTiming

/-! The kernel gate of inverter instance 83216 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_83216_K0 : Measures := ⟨(48051 / 100000 : Rat), (48873 / 100000 : Rat), (24231 / 50000 : Rat), (411 / 100000 : Rat), (187 / 1000000 : Rat), (3911 / 100000 : Rat), (3517 / 1000000 : Rat), (5879 / 1000000 : Rat), (24941 / 1000000 : Rat), (985613 / 1000000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (254833 / 500000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_83216_K3 : Measures := ⟨(48051 / 100000 : Rat), (48873 / 100000 : Rat), (24231 / 50000 : Rat), (411 / 100000 : Rat), (187 / 1000000 : Rat), (3911 / 100000 : Rat), (3517 / 1000000 : Rat), (5879 / 1000000 : Rat), (24941 / 1000000 : Rat), (985613 / 1000000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (254833 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_83216_K0 : check design m_83216_K0 k_K0 timing = true := by decide +kernel

theorem Order_83216_K0 : decide (Order design m_83216_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_83216_K0 : decide (SilenceBefore design m_83216_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_83216_K0 : decide (SilenceAfter design m_83216_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_83216_K0 : decide (FiringBefore design m_83216_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_83216_K0 : decide (FiringAfter design m_83216_K0 k_K0) = true := by decide +kernel
theorem Timing_83216_K0 : decide (Timing design m_83216_K0 timing) = true := by decide +kernel

theorem premises_83216_K0 : Premises design m_83216_K0 k_K0 timing := check_sound check_83216_K0

theorem inverterRead_83216_K0 : InverterRead timing (absentRead m_83216_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_83216_K0

theorem check_83216_K3 : check design m_83216_K3 k_K3 timing = true := by decide +kernel

theorem Order_83216_K3 : decide (Order design m_83216_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_83216_K3 : decide (SilenceBefore design m_83216_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_83216_K3 : decide (SilenceAfter design m_83216_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_83216_K3 : decide (FiringBefore design m_83216_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_83216_K3 : decide (FiringAfter design m_83216_K3 k_K3) = true := by decide +kernel
theorem Timing_83216_K3 : decide (Timing design m_83216_K3 timing) = true := by decide +kernel

theorem premises_83216_K3 : Premises design m_83216_K3 k_K3 timing := check_sound check_83216_K3

theorem inverterRead_83216_K3 : InverterRead timing (absentRead m_83216_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_83216_K3

theorem StateBound_83216 : decide (StateBound design (903361 / 1000000 : Rat) (1217407 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
