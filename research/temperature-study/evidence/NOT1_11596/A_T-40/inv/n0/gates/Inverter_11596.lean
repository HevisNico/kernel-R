import InverterInstanceTiming

/-! The kernel gate of inverter instance 11596 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_11596_K0 : Measures := ⟨(9523 / 20000 : Rat), (23869 / 50000 : Rat), (95353 / 200000 : Rat), (123 / 200000 : Rat), (19 / 200000 : Rat), (43777 / 1000000 : Rat), (7021 / 1000000 : Rat), (13477 / 1000000 : Rat), (5797 / 500000 : Rat), (966879 / 1000000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (515339 / 1000000 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_11596_K3 : Measures := ⟨(9523 / 20000 : Rat), (23869 / 50000 : Rat), (95353 / 200000 : Rat), (123 / 200000 : Rat), (19 / 200000 : Rat), (43777 / 1000000 : Rat), (7021 / 1000000 : Rat), (13477 / 1000000 : Rat), (5797 / 500000 : Rat), (966879 / 1000000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (515339 / 1000000 : Rat), (191 / 1000 : Rat)⟩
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

theorem StateBound_11596 : decide (StateBound design (888473 / 1000000 : Rat) (241271 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
