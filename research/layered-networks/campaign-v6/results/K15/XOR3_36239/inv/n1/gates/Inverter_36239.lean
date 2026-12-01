import InverterInstanceTiming

/-! The kernel gate of inverter instance 36239 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_36239_K0 : Measures := ⟨(48039 / 100000 : Rat), (6109 / 12500 : Rat), (96911 / 200000 : Rat), (833 / 200000 : Rat), (159 / 1000000 : Rat), (21337 / 500000 : Rat), (2593 / 500000 : Rat), (8351 / 500000 : Rat), (18969 / 1000000 : Rat), (97661 / 100000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (256191 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_36239_K3 : Measures := ⟨(48039 / 100000 : Rat), (6109 / 12500 : Rat), (96911 / 200000 : Rat), (833 / 200000 : Rat), (159 / 1000000 : Rat), (21337 / 500000 : Rat), (2593 / 500000 : Rat), (8351 / 500000 : Rat), (18969 / 1000000 : Rat), (97661 / 100000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (256191 / 500000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_36239_K0 : check design m_36239_K0 k_K0 timing = true := by decide +kernel

theorem Order_36239_K0 : decide (Order design m_36239_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_36239_K0 : decide (SilenceBefore design m_36239_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_36239_K0 : decide (SilenceAfter design m_36239_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_36239_K0 : decide (FiringBefore design m_36239_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_36239_K0 : decide (FiringAfter design m_36239_K0 k_K0) = true := by decide +kernel
theorem Timing_36239_K0 : decide (Timing design m_36239_K0 timing) = true := by decide +kernel

theorem premises_36239_K0 : Premises design m_36239_K0 k_K0 timing := check_sound check_36239_K0

theorem inverterRead_36239_K0 : InverterRead timing (absentRead m_36239_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36239_K0

theorem check_36239_K3 : check design m_36239_K3 k_K3 timing = true := by decide +kernel

theorem Order_36239_K3 : decide (Order design m_36239_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_36239_K3 : decide (SilenceBefore design m_36239_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_36239_K3 : decide (SilenceAfter design m_36239_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_36239_K3 : decide (FiringBefore design m_36239_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_36239_K3 : decide (FiringAfter design m_36239_K3 k_K3) = true := by decide +kernel
theorem Timing_36239_K3 : decide (Timing design m_36239_K3 timing) = true := by decide +kernel

theorem premises_36239_K3 : Premises design m_36239_K3 k_K3 timing := check_sound check_36239_K3

theorem inverterRead_36239_K3 : InverterRead timing (absentRead m_36239_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36239_K3

theorem StateBound_36239 : decide (StateBound design (895119 / 1000000 : Rat) (48427 / 40000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
