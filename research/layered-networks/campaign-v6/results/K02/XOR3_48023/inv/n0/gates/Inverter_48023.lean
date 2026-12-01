import InverterInstanceTiming

/-! The kernel gate of inverter instance 48023 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_48023_K0 : Measures := ⟨(48041 / 100000 : Rat), (6109 / 12500 : Rat), (96913 / 200000 : Rat), (831 / 200000 : Rat), (147 / 1000000 : Rat), (4941 / 125000 : Rat), (5639 / 1000000 : Rat), (31983 / 1000000 : Rat), (347 / 20000 : Rat), (195501 / 200000 : Rat), (513 / 500000 : Rat), (1027 / 1000000 : Rat), (104223 / 200000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_48023_K3 : Measures := ⟨(48041 / 100000 : Rat), (6109 / 12500 : Rat), (96913 / 200000 : Rat), (831 / 200000 : Rat), (147 / 1000000 : Rat), (4941 / 125000 : Rat), (5639 / 1000000 : Rat), (31983 / 1000000 : Rat), (347 / 20000 : Rat), (195501 / 200000 : Rat), (513 / 500000 : Rat), (1027 / 1000000 : Rat), (104223 / 200000 : Rat), (37 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_48023_K0 : check design m_48023_K0 k_K0 timing = true := by decide +kernel

theorem Order_48023_K0 : decide (Order design m_48023_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_48023_K0 : decide (SilenceBefore design m_48023_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_48023_K0 : decide (SilenceAfter design m_48023_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_48023_K0 : decide (FiringBefore design m_48023_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_48023_K0 : decide (FiringAfter design m_48023_K0 k_K0) = true := by decide +kernel
theorem Timing_48023_K0 : decide (Timing design m_48023_K0 timing) = true := by decide +kernel

theorem premises_48023_K0 : Premises design m_48023_K0 k_K0 timing := check_sound check_48023_K0

theorem inverterRead_48023_K0 : InverterRead timing (absentRead m_48023_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_48023_K0

theorem check_48023_K3 : check design m_48023_K3 k_K3 timing = true := by decide +kernel

theorem Order_48023_K3 : decide (Order design m_48023_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_48023_K3 : decide (SilenceBefore design m_48023_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_48023_K3 : decide (SilenceAfter design m_48023_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_48023_K3 : decide (FiringBefore design m_48023_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_48023_K3 : decide (FiringAfter design m_48023_K3 k_K3) = true := by decide +kernel
theorem Timing_48023_K3 : decide (Timing design m_48023_K3 timing) = true := by decide +kernel

theorem premises_48023_K3 : Premises design m_48023_K3 k_K3 timing := check_sound check_48023_K3

theorem inverterRead_48023_K3 : InverterRead timing (absentRead m_48023_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_48023_K3

theorem StateBound_48023 : decide (StateBound design (896003 / 1000000 : Rat) (48583 / 40000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
