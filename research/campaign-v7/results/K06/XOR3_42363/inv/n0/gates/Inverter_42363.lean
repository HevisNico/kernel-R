import InverterInstanceTiming

/-! The kernel gate of inverter instance 42363 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_42363_K0 : Measures := ⟨(48059 / 100000 : Rat), (48877 / 100000 : Rat), (12117 / 25000 : Rat), (409 / 100000 : Rat), (33 / 250000 : Rat), (31653 / 1000000 : Rat), (2299 / 1000000 : Rat), (2519 / 200000 : Rat), (33011 / 1000000 : Rat), (96761 / 100000 : Rat), (1041 / 1000000 : Rat), (521 / 500000 : Rat), (262929 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_42363_K3 : Measures := ⟨(48059 / 100000 : Rat), (48877 / 100000 : Rat), (12117 / 25000 : Rat), (409 / 100000 : Rat), (33 / 250000 : Rat), (31653 / 1000000 : Rat), (2299 / 1000000 : Rat), (2519 / 200000 : Rat), (33011 / 1000000 : Rat), (96761 / 100000 : Rat), (1041 / 1000000 : Rat), (521 / 500000 : Rat), (262929 / 500000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_42363_K0 : check design m_42363_K0 k_K0 timing = true := by decide +kernel

theorem Order_42363_K0 : decide (Order design m_42363_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_42363_K0 : decide (SilenceBefore design m_42363_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_42363_K0 : decide (SilenceAfter design m_42363_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_42363_K0 : decide (FiringBefore design m_42363_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_42363_K0 : decide (FiringAfter design m_42363_K0 k_K0) = true := by decide +kernel
theorem Timing_42363_K0 : decide (Timing design m_42363_K0 timing) = true := by decide +kernel

theorem premises_42363_K0 : Premises design m_42363_K0 k_K0 timing := check_sound check_42363_K0

theorem inverterRead_42363_K0 : InverterRead timing (absentRead m_42363_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_42363_K0

theorem check_42363_K3 : check design m_42363_K3 k_K3 timing = true := by decide +kernel

theorem Order_42363_K3 : decide (Order design m_42363_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_42363_K3 : decide (SilenceBefore design m_42363_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_42363_K3 : decide (SilenceAfter design m_42363_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_42363_K3 : decide (FiringBefore design m_42363_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_42363_K3 : decide (FiringAfter design m_42363_K3 k_K3) = true := by decide +kernel
theorem Timing_42363_K3 : decide (Timing design m_42363_K3 timing) = true := by decide +kernel

theorem premises_42363_K3 : Premises design m_42363_K3 k_K3 timing := check_sound check_42363_K3

theorem inverterRead_42363_K3 : InverterRead timing (absentRead m_42363_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_42363_K3

theorem StateBound_42363 : decide (StateBound design (886899 / 1000000 : Rat) (242271 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
