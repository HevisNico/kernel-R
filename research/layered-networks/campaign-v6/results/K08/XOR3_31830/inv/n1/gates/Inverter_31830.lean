import InverterInstanceTiming

/-! The kernel gate of inverter instance 31830 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_31830_K0 : Measures := ⟨(6009 / 12500 : Rat), (24437 / 50000 : Rat), (48473 / 100000 : Rat), (401 / 100000 : Rat), (77 / 500000 : Rat), (29951 / 500000 : Rat), (17 / 6250 : Rat), (21817 / 1000000 : Rat), (10607 / 500000 : Rat), (941201 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (258413 / 500000 : Rat), (183 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_31830_K3 : Measures := ⟨(6009 / 12500 : Rat), (24437 / 50000 : Rat), (48473 / 100000 : Rat), (401 / 100000 : Rat), (77 / 500000 : Rat), (29951 / 500000 : Rat), (17 / 6250 : Rat), (21817 / 1000000 : Rat), (10607 / 500000 : Rat), (941201 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (258413 / 500000 : Rat), (91 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_31830_K0 : check design m_31830_K0 k_K0 timing = true := by decide +kernel

theorem Order_31830_K0 : decide (Order design m_31830_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_31830_K0 : decide (SilenceBefore design m_31830_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_31830_K0 : decide (SilenceAfter design m_31830_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_31830_K0 : decide (FiringBefore design m_31830_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_31830_K0 : decide (FiringAfter design m_31830_K0 k_K0) = true := by decide +kernel
theorem Timing_31830_K0 : decide (Timing design m_31830_K0 timing) = true := by decide +kernel

theorem premises_31830_K0 : Premises design m_31830_K0 k_K0 timing := check_sound check_31830_K0

theorem inverterRead_31830_K0 : InverterRead timing (absentRead m_31830_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_31830_K0

theorem check_31830_K3 : check design m_31830_K3 k_K3 timing = true := by decide +kernel

theorem Order_31830_K3 : decide (Order design m_31830_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_31830_K3 : decide (SilenceBefore design m_31830_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_31830_K3 : decide (SilenceAfter design m_31830_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_31830_K3 : decide (FiringBefore design m_31830_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_31830_K3 : decide (FiringAfter design m_31830_K3 k_K3) = true := by decide +kernel
theorem Timing_31830_K3 : decide (Timing design m_31830_K3 timing) = true := by decide +kernel

theorem premises_31830_K3 : Premises design m_31830_K3 k_K3 timing := check_sound check_31830_K3

theorem inverterRead_31830_K3 : InverterRead timing (absentRead m_31830_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_31830_K3

theorem StateBound_31830 : decide (StateBound design (862757 / 1000000 : Rat) (310607 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
