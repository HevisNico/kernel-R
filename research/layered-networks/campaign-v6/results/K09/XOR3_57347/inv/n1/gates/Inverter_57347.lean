import InverterInstanceTiming

/-! The kernel gate of inverter instance 57347 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_57347_K0 : Measures := ⟨(1503 / 3125 : Rat), (24437 / 50000 : Rat), (9697 / 20000 : Rat), (389 / 100000 : Rat), (149 / 1000000 : Rat), (8023 / 125000 : Rat), (4753 / 1000000 : Rat), (4831 / 250000 : Rat), (49 / 200000 : Rat), (891147 / 1000000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (102231 / 200000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_57347_K3 : Measures := ⟨(1503 / 3125 : Rat), (24437 / 50000 : Rat), (9697 / 20000 : Rat), (389 / 100000 : Rat), (149 / 1000000 : Rat), (8023 / 125000 : Rat), (4753 / 1000000 : Rat), (4831 / 250000 : Rat), (49 / 200000 : Rat), (891147 / 1000000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (102231 / 200000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_57347_K0 : check design m_57347_K0 k_K0 timing = true := by decide +kernel

theorem Order_57347_K0 : decide (Order design m_57347_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_57347_K0 : decide (SilenceBefore design m_57347_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_57347_K0 : decide (SilenceAfter design m_57347_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_57347_K0 : decide (FiringBefore design m_57347_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_57347_K0 : decide (FiringAfter design m_57347_K0 k_K0) = true := by decide +kernel
theorem Timing_57347_K0 : decide (Timing design m_57347_K0 timing) = true := by decide +kernel

theorem premises_57347_K0 : Premises design m_57347_K0 k_K0 timing := check_sound check_57347_K0

theorem inverterRead_57347_K0 : InverterRead timing (absentRead m_57347_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_57347_K0

theorem check_57347_K3 : check design m_57347_K3 k_K3 timing = true := by decide +kernel

theorem Order_57347_K3 : decide (Order design m_57347_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_57347_K3 : decide (SilenceBefore design m_57347_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_57347_K3 : decide (SilenceAfter design m_57347_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_57347_K3 : decide (FiringBefore design m_57347_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_57347_K3 : decide (FiringAfter design m_57347_K3 k_K3) = true := by decide +kernel
theorem Timing_57347_K3 : decide (Timing design m_57347_K3 timing) = true := by decide +kernel

theorem premises_57347_K3 : Premises design m_57347_K3 k_K3 timing := check_sound check_57347_K3

theorem inverterRead_57347_K3 : InverterRead timing (absentRead m_57347_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_57347_K3

theorem StateBound_57347 : decide (StateBound design (408481 / 500000 : Rat) (248821 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
