import InverterInstanceTiming

/-! The kernel gate of inverter instance 75600 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_75600_K0 : Measures := ⟨(6009 / 12500 : Rat), (391 / 800 : Rat), (96947 / 200000 : Rat), (803 / 200000 : Rat), (17 / 125000 : Rat), (49341 / 1000000 : Rat), (3833 / 1000000 : Rat), (5913 / 250000 : Rat), (11457 / 500000 : Rat), (481137 / 500000 : Rat), (993 / 1000000 : Rat), (497 / 500000 : Rat), (507743 / 1000000 : Rat), (37 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_75600_K3 : Measures := ⟨(6009 / 12500 : Rat), (391 / 800 : Rat), (96947 / 200000 : Rat), (803 / 200000 : Rat), (17 / 125000 : Rat), (49341 / 1000000 : Rat), (3833 / 1000000 : Rat), (5913 / 250000 : Rat), (11457 / 500000 : Rat), (481137 / 500000 : Rat), (993 / 1000000 : Rat), (497 / 500000 : Rat), (507743 / 1000000 : Rat), (23 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_75600_K0 : check design m_75600_K0 k_K0 timing = true := by decide +kernel

theorem Order_75600_K0 : decide (Order design m_75600_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_75600_K0 : decide (SilenceBefore design m_75600_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_75600_K0 : decide (SilenceAfter design m_75600_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_75600_K0 : decide (FiringBefore design m_75600_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_75600_K0 : decide (FiringAfter design m_75600_K0 k_K0) = true := by decide +kernel
theorem Timing_75600_K0 : decide (Timing design m_75600_K0 timing) = true := by decide +kernel

theorem premises_75600_K0 : Premises design m_75600_K0 k_K0 timing := check_sound check_75600_K0

theorem inverterRead_75600_K0 : InverterRead timing (absentRead m_75600_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_75600_K0

theorem check_75600_K3 : check design m_75600_K3 k_K3 timing = true := by decide +kernel

theorem Order_75600_K3 : decide (Order design m_75600_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_75600_K3 : decide (SilenceBefore design m_75600_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_75600_K3 : decide (SilenceAfter design m_75600_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_75600_K3 : decide (FiringBefore design m_75600_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_75600_K3 : decide (FiringAfter design m_75600_K3 k_K3) = true := by decide +kernel
theorem Timing_75600_K3 : decide (Timing design m_75600_K3 timing) = true := by decide +kernel

theorem premises_75600_K3 : Premises design m_75600_K3 k_K3 timing := check_sound check_75600_K3

theorem inverterRead_75600_K3 : InverterRead timing (absentRead m_75600_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_75600_K3

theorem StateBound_75600 : decide (StateBound design (441003 / 500000 : Rat) (1230811 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
