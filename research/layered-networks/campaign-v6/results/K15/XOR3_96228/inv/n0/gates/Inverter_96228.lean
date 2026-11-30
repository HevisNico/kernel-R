import InverterInstanceTiming

/-! The kernel gate of inverter instance 96228 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_96228_K0 : Measures := ⟨(24037 / 50000 : Rat), (48877 / 100000 : Rat), (96951 / 200000 : Rat), (803 / 200000 : Rat), (31 / 200000 : Rat), (4477 / 100000 : Rat), (1417 / 500000 : Rat), (9109 / 1000000 : Rat), (5283 / 250000 : Rat), (986689 / 1000000 : Rat), (203 / 200000 : Rat), (127 / 125000 : Rat), (510739 / 1000000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_96228_K3 : Measures := ⟨(24037 / 50000 : Rat), (48877 / 100000 : Rat), (96951 / 200000 : Rat), (803 / 200000 : Rat), (31 / 200000 : Rat), (4477 / 100000 : Rat), (1417 / 500000 : Rat), (9109 / 1000000 : Rat), (5283 / 250000 : Rat), (986689 / 1000000 : Rat), (203 / 200000 : Rat), (127 / 125000 : Rat), (510739 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_96228_K0 : check design m_96228_K0 k_K0 timing = true := by decide +kernel

theorem Order_96228_K0 : decide (Order design m_96228_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_96228_K0 : decide (SilenceBefore design m_96228_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_96228_K0 : decide (SilenceAfter design m_96228_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_96228_K0 : decide (FiringBefore design m_96228_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_96228_K0 : decide (FiringAfter design m_96228_K0 k_K0) = true := by decide +kernel
theorem Timing_96228_K0 : decide (Timing design m_96228_K0 timing) = true := by decide +kernel

theorem premises_96228_K0 : Premises design m_96228_K0 k_K0 timing := check_sound check_96228_K0

theorem inverterRead_96228_K0 : InverterRead timing (absentRead m_96228_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_96228_K0

theorem check_96228_K3 : check design m_96228_K3 k_K3 timing = true := by decide +kernel

theorem Order_96228_K3 : decide (Order design m_96228_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_96228_K3 : decide (SilenceBefore design m_96228_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_96228_K3 : decide (SilenceAfter design m_96228_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_96228_K3 : decide (FiringBefore design m_96228_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_96228_K3 : decide (FiringAfter design m_96228_K3 k_K3) = true := by decide +kernel
theorem Timing_96228_K3 : decide (Timing design m_96228_K3 timing) = true := by decide +kernel

theorem premises_96228_K3 : Premises design m_96228_K3 k_K3 timing := check_sound check_96228_K3

theorem inverterRead_96228_K3 : InverterRead timing (absentRead m_96228_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_96228_K3

theorem StateBound_96228 : decide (StateBound design (226071 / 250000 : Rat) (304281 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
