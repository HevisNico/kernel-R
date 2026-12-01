import InverterInstanceTiming

/-! The kernel gate of inverter instance 37912 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_37912_K0 : Measures := ⟨(48089 / 100000 : Rat), (12219 / 25000 : Rat), (19393 / 40000 : Rat), (787 / 200000 : Rat), (33 / 250000 : Rat), (48017 / 1000000 : Rat), (3487 / 500000 : Rat), (3311 / 200000 : Rat), (513 / 100000 : Rat), (985487 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (20599 / 40000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_37912_K3 : Measures := ⟨(48089 / 100000 : Rat), (12219 / 25000 : Rat), (19393 / 40000 : Rat), (787 / 200000 : Rat), (33 / 250000 : Rat), (48017 / 1000000 : Rat), (3487 / 500000 : Rat), (3311 / 200000 : Rat), (513 / 100000 : Rat), (985487 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (20599 / 40000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_37912_K0 : check design m_37912_K0 k_K0 timing = true := by decide +kernel

theorem Order_37912_K0 : decide (Order design m_37912_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_37912_K0 : decide (SilenceBefore design m_37912_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_37912_K0 : decide (SilenceAfter design m_37912_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_37912_K0 : decide (FiringBefore design m_37912_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_37912_K0 : decide (FiringAfter design m_37912_K0 k_K0) = true := by decide +kernel
theorem Timing_37912_K0 : decide (Timing design m_37912_K0 timing) = true := by decide +kernel

theorem premises_37912_K0 : Premises design m_37912_K0 k_K0 timing := check_sound check_37912_K0

theorem inverterRead_37912_K0 : InverterRead timing (absentRead m_37912_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_37912_K0

theorem check_37912_K3 : check design m_37912_K3 k_K3 timing = true := by decide +kernel

theorem Order_37912_K3 : decide (Order design m_37912_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_37912_K3 : decide (SilenceBefore design m_37912_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_37912_K3 : decide (SilenceAfter design m_37912_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_37912_K3 : decide (FiringBefore design m_37912_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_37912_K3 : decide (FiringAfter design m_37912_K3 k_K3) = true := by decide +kernel
theorem Timing_37912_K3 : decide (Timing design m_37912_K3 timing) = true := by decide +kernel

theorem premises_37912_K3 : Premises design m_37912_K3 k_K3 timing := check_sound check_37912_K3

theorem inverterRead_37912_K3 : InverterRead timing (absentRead m_37912_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_37912_K3

theorem StateBound_37912 : decide (StateBound design (903143 / 1000000 : Rat) (1230641 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
