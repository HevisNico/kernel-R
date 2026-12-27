import InverterInstanceTiming

/-! The kernel gate of inverter instance 58643 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_58643_K0 : Measures := ⟨(48073 / 100000 : Rat), (6109 / 12500 : Rat), (19389 / 40000 : Rat), (799 / 200000 : Rat), (7 / 50000 : Rat), (52227 / 1000000 : Rat), (3487 / 1000000 : Rat), (269 / 31250 : Rat), (989 / 50000 : Rat), (493731 / 500000 : Rat), (51 / 50000 : Rat), (1021 / 1000000 : Rat), (6483 / 12500 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_58643_K3 : Measures := ⟨(48073 / 100000 : Rat), (6109 / 12500 : Rat), (19389 / 40000 : Rat), (799 / 200000 : Rat), (7 / 50000 : Rat), (52227 / 1000000 : Rat), (3487 / 1000000 : Rat), (269 / 31250 : Rat), (989 / 50000 : Rat), (493731 / 500000 : Rat), (51 / 50000 : Rat), (1021 / 1000000 : Rat), (6483 / 12500 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_58643_K0 : check design m_58643_K0 k_K0 timing = true := by decide +kernel

theorem Order_58643_K0 : decide (Order design m_58643_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_58643_K0 : decide (SilenceBefore design m_58643_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_58643_K0 : decide (SilenceAfter design m_58643_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_58643_K0 : decide (FiringBefore design m_58643_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_58643_K0 : decide (FiringAfter design m_58643_K0 k_K0) = true := by decide +kernel
theorem Timing_58643_K0 : decide (Timing design m_58643_K0 timing) = true := by decide +kernel

theorem premises_58643_K0 : Premises design m_58643_K0 k_K0 timing := check_sound check_58643_K0

theorem inverterRead_58643_K0 : InverterRead timing (absentRead m_58643_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_58643_K0

theorem check_58643_K3 : check design m_58643_K3 k_K3 timing = true := by decide +kernel

theorem Order_58643_K3 : decide (Order design m_58643_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_58643_K3 : decide (SilenceBefore design m_58643_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_58643_K3 : decide (SilenceAfter design m_58643_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_58643_K3 : decide (FiringBefore design m_58643_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_58643_K3 : decide (FiringAfter design m_58643_K3 k_K3) = true := by decide +kernel
theorem Timing_58643_K3 : decide (Timing design m_58643_K3 timing) = true := by decide +kernel

theorem premises_58643_K3 : Premises design m_58643_K3 k_K3 timing := check_sound check_58643_K3

theorem inverterRead_58643_K3 : InverterRead timing (absentRead m_58643_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_58643_K3

theorem StateBound_58643 : decide (StateBound design (452487 / 500000 : Rat) (1230901 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
