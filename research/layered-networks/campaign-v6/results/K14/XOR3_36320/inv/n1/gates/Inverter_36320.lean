import InverterInstanceTiming

/-! The kernel gate of inverter instance 36320 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_36320_K0 : Measures := ⟨(24017 / 50000 : Rat), (24439 / 50000 : Rat), (6057 / 12500 : Rat), (211 / 50000 : Rat), (139 / 1000000 : Rat), (38731 / 1000000 : Rat), (443 / 200000 : Rat), (12023 / 500000 : Rat), (24727 / 1000000 : Rat), (948687 / 1000000 : Rat), (513 / 500000 : Rat), (1027 / 1000000 : Rat), (261721 / 500000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_36320_K3 : Measures := ⟨(24017 / 50000 : Rat), (24439 / 50000 : Rat), (6057 / 12500 : Rat), (211 / 50000 : Rat), (139 / 1000000 : Rat), (38731 / 1000000 : Rat), (443 / 200000 : Rat), (12023 / 500000 : Rat), (24727 / 1000000 : Rat), (948687 / 1000000 : Rat), (513 / 500000 : Rat), (1027 / 1000000 : Rat), (261721 / 500000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_36320_K0 : check design m_36320_K0 k_K0 timing = true := by decide +kernel

theorem Order_36320_K0 : decide (Order design m_36320_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_36320_K0 : decide (SilenceBefore design m_36320_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_36320_K0 : decide (SilenceAfter design m_36320_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_36320_K0 : decide (FiringBefore design m_36320_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_36320_K0 : decide (FiringAfter design m_36320_K0 k_K0) = true := by decide +kernel
theorem Timing_36320_K0 : decide (Timing design m_36320_K0 timing) = true := by decide +kernel

theorem premises_36320_K0 : Premises design m_36320_K0 k_K0 timing := check_sound check_36320_K0

theorem inverterRead_36320_K0 : InverterRead timing (absentRead m_36320_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36320_K0

theorem check_36320_K3 : check design m_36320_K3 k_K3 timing = true := by decide +kernel

theorem Order_36320_K3 : decide (Order design m_36320_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_36320_K3 : decide (SilenceBefore design m_36320_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_36320_K3 : decide (SilenceAfter design m_36320_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_36320_K3 : decide (FiringBefore design m_36320_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_36320_K3 : decide (FiringAfter design m_36320_K3 k_K3) = true := by decide +kernel
theorem Timing_36320_K3 : decide (Timing design m_36320_K3 timing) = true := by decide +kernel

theorem premises_36320_K3 : Premises design m_36320_K3 k_K3 timing := check_sound check_36320_K3

theorem inverterRead_36320_K3 : InverterRead timing (absentRead m_36320_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36320_K3

theorem StateBound_36320 : decide (StateBound design (434769 / 500000 : Rat) (1212359 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
