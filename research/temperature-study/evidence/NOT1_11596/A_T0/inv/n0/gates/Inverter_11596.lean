import InverterInstanceTiming

/-! The kernel gate of inverter instance 11596 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_11596_K0 : Measures := ⟨(479099 / 1000000 : Rat), (48809 / 100000 : Rat), (967189 / 2000000 : Rat), (8991 / 2000000 : Rat), (33 / 250000 : Rat), (8617 / 200000 : Rat), (2639 / 1000000 : Rat), (11383 / 1000000 : Rat), (2019 / 250000 : Rat), (482637 / 500000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (16111 / 31250 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_11596_K3 : Measures := ⟨(479099 / 1000000 : Rat), (48809 / 100000 : Rat), (967189 / 2000000 : Rat), (8991 / 2000000 : Rat), (33 / 250000 : Rat), (8617 / 200000 : Rat), (2639 / 1000000 : Rat), (11383 / 1000000 : Rat), (2019 / 250000 : Rat), (482637 / 500000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (16111 / 31250 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_11596_K0 : check design m_11596_K0 k_K0 timing = true := by decide +kernel

theorem Order_11596_K0 : decide (Order design m_11596_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_11596_K0 : decide (SilenceBefore design m_11596_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_11596_K0 : decide (SilenceAfter design m_11596_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_11596_K0 : decide (FiringBefore design m_11596_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_11596_K0 : decide (FiringAfter design m_11596_K0 k_K0) = true := by decide +kernel
theorem Timing_11596_K0 : decide (Timing design m_11596_K0 timing) = true := by decide +kernel

theorem premises_11596_K0 : Premises design m_11596_K0 k_K0 timing := check_sound check_11596_K0

theorem inverterRead_11596_K0 : InverterRead timing (absentRead m_11596_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_11596_K0

theorem check_11596_K3 : check design m_11596_K3 k_K3 timing = true := by decide +kernel

theorem Order_11596_K3 : decide (Order design m_11596_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_11596_K3 : decide (SilenceBefore design m_11596_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_11596_K3 : decide (SilenceAfter design m_11596_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_11596_K3 : decide (FiringBefore design m_11596_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_11596_K3 : decide (FiringAfter design m_11596_K3 k_K3) = true := by decide +kernel
theorem Timing_11596_K3 : decide (Timing design m_11596_K3 timing) = true := by decide +kernel

theorem premises_11596_K3 : Premises design m_11596_K3 k_K3 timing := check_sound check_11596_K3

theorem inverterRead_11596_K3 : InverterRead timing (absentRead m_11596_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_11596_K3

theorem StateBound_11596 : decide (StateBound design (886059 / 1000000 : Rat) (1209597 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
