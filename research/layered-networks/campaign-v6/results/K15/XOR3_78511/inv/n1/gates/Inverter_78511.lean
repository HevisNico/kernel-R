import InverterInstanceTiming

/-! The kernel gate of inverter instance 78511 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_78511_K0 : Measures := ⟨(48051 / 100000 : Rat), (391 / 800 : Rat), (48463 / 100000 : Rat), (103 / 25000 : Rat), (81 / 500000 : Rat), (25239 / 500000 : Rat), (4367 / 1000000 : Rat), (21001 / 1000000 : Rat), (7061 / 500000 : Rat), (463567 / 500000 : Rat), (1007 / 1000000 : Rat), (63 / 62500 : Rat), (102349 / 200000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_78511_K3 : Measures := ⟨(48051 / 100000 : Rat), (391 / 800 : Rat), (48463 / 100000 : Rat), (103 / 25000 : Rat), (81 / 500000 : Rat), (25239 / 500000 : Rat), (4367 / 1000000 : Rat), (21001 / 1000000 : Rat), (7061 / 500000 : Rat), (463567 / 500000 : Rat), (1007 / 1000000 : Rat), (63 / 62500 : Rat), (102349 / 200000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_78511_K0 : check design m_78511_K0 k_K0 timing = true := by decide +kernel

theorem Order_78511_K0 : decide (Order design m_78511_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_78511_K0 : decide (SilenceBefore design m_78511_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_78511_K0 : decide (SilenceAfter design m_78511_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_78511_K0 : decide (FiringBefore design m_78511_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_78511_K0 : decide (FiringAfter design m_78511_K0 k_K0) = true := by decide +kernel
theorem Timing_78511_K0 : decide (Timing design m_78511_K0 timing) = true := by decide +kernel

theorem premises_78511_K0 : Premises design m_78511_K0 k_K0 timing := check_sound check_78511_K0

theorem inverterRead_78511_K0 : InverterRead timing (absentRead m_78511_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_78511_K0

theorem check_78511_K3 : check design m_78511_K3 k_K3 timing = true := by decide +kernel

theorem Order_78511_K3 : decide (Order design m_78511_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_78511_K3 : decide (SilenceBefore design m_78511_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_78511_K3 : decide (SilenceAfter design m_78511_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_78511_K3 : decide (FiringBefore design m_78511_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_78511_K3 : decide (FiringAfter design m_78511_K3 k_K3) = true := by decide +kernel
theorem Timing_78511_K3 : decide (Timing design m_78511_K3 timing) = true := by decide +kernel

theorem premises_78511_K3 : Premises design m_78511_K3 k_K3 timing := check_sound check_78511_K3

theorem inverterRead_78511_K3 : InverterRead timing (absentRead m_78511_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_78511_K3

theorem StateBound_78511 : decide (StateBound design (849837 / 1000000 : Rat) (152649 / 125000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
