import InverterInstanceTiming

/-! The kernel gate of inverter instance 98354 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_98354_K0 : Measures := ⟨(48117 / 100000 : Rat), (12219 / 25000 : Rat), (96993 / 200000 : Rat), (759 / 200000 : Rat), (153 / 1000000 : Rat), (33571 / 500000 : Rat), (11 / 3125 : Rat), (5831 / 1000000 : Rat), (449 / 250000 : Rat), (471107 / 500000 : Rat), (203 / 200000 : Rat), (127 / 125000 : Rat), (255199 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_98354_K3 : Measures := ⟨(48117 / 100000 : Rat), (12219 / 25000 : Rat), (96993 / 200000 : Rat), (759 / 200000 : Rat), (153 / 1000000 : Rat), (33571 / 500000 : Rat), (11 / 3125 : Rat), (5831 / 1000000 : Rat), (449 / 250000 : Rat), (471107 / 500000 : Rat), (203 / 200000 : Rat), (127 / 125000 : Rat), (255199 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_98354_K0 : check design m_98354_K0 k_K0 timing = true := by decide +kernel

theorem Order_98354_K0 : decide (Order design m_98354_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_98354_K0 : decide (SilenceBefore design m_98354_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_98354_K0 : decide (SilenceAfter design m_98354_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_98354_K0 : decide (FiringBefore design m_98354_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_98354_K0 : decide (FiringAfter design m_98354_K0 k_K0) = true := by decide +kernel
theorem Timing_98354_K0 : decide (Timing design m_98354_K0 timing) = true := by decide +kernel

theorem premises_98354_K0 : Premises design m_98354_K0 k_K0 timing := check_sound check_98354_K0

theorem inverterRead_98354_K0 : InverterRead timing (absentRead m_98354_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98354_K0

theorem check_98354_K3 : check design m_98354_K3 k_K3 timing = true := by decide +kernel

theorem Order_98354_K3 : decide (Order design m_98354_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_98354_K3 : decide (SilenceBefore design m_98354_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_98354_K3 : decide (SilenceAfter design m_98354_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_98354_K3 : decide (FiringBefore design m_98354_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_98354_K3 : decide (FiringAfter design m_98354_K3 k_K3) = true := by decide +kernel
theorem Timing_98354_K3 : decide (Timing design m_98354_K3 timing) = true := by decide +kernel

theorem premises_98354_K3 : Premises design m_98354_K3 k_K3 timing := check_sound check_98354_K3

theorem inverterRead_98354_K3 : InverterRead timing (absentRead m_98354_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98354_K3

theorem StateBound_98354 : decide (StateBound design (863729 / 1000000 : Rat) (623173 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
