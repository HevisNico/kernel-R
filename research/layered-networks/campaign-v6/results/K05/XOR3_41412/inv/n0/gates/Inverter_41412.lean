import InverterInstanceTiming

/-! The kernel gate of inverter instance 41412 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_41412_K0 : Measures := ⟨(9619 / 20000 : Rat), (48879 / 100000 : Rat), (48487 / 100000 : Rat), (49 / 12500 : Rat), (151 / 1000000 : Rat), (51027 / 1000000 : Rat), (1109 / 250000 : Rat), (8851 / 1000000 : Rat), (15021 / 500000 : Rat), (466513 / 500000 : Rat), (131 / 125000 : Rat), (1049 / 1000000 : Rat), (260511 / 500000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_41412_K3 : Measures := ⟨(9619 / 20000 : Rat), (48879 / 100000 : Rat), (48487 / 100000 : Rat), (49 / 12500 : Rat), (151 / 1000000 : Rat), (51027 / 1000000 : Rat), (1109 / 250000 : Rat), (8851 / 1000000 : Rat), (15021 / 500000 : Rat), (466513 / 500000 : Rat), (131 / 125000 : Rat), (1049 / 1000000 : Rat), (260511 / 500000 : Rat), (37 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_41412_K0 : check design m_41412_K0 k_K0 timing = true := by decide +kernel

theorem Order_41412_K0 : decide (Order design m_41412_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_41412_K0 : decide (SilenceBefore design m_41412_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_41412_K0 : decide (SilenceAfter design m_41412_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_41412_K0 : decide (FiringBefore design m_41412_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_41412_K0 : decide (FiringAfter design m_41412_K0 k_K0) = true := by decide +kernel
theorem Timing_41412_K0 : decide (Timing design m_41412_K0 timing) = true := by decide +kernel

theorem premises_41412_K0 : Premises design m_41412_K0 k_K0 timing := check_sound check_41412_K0

theorem inverterRead_41412_K0 : InverterRead timing (absentRead m_41412_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_41412_K0

theorem check_41412_K3 : check design m_41412_K3 k_K3 timing = true := by decide +kernel

theorem Order_41412_K3 : decide (Order design m_41412_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_41412_K3 : decide (SilenceBefore design m_41412_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_41412_K3 : decide (SilenceAfter design m_41412_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_41412_K3 : decide (FiringBefore design m_41412_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_41412_K3 : decide (FiringAfter design m_41412_K3 k_K3) = true := by decide +kernel
theorem Timing_41412_K3 : decide (Timing design m_41412_K3 timing) = true := by decide +kernel

theorem premises_41412_K3 : Premises design m_41412_K3 k_K3 timing := check_sound check_41412_K3

theorem inverterRead_41412_K3 : InverterRead timing (absentRead m_41412_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_41412_K3

theorem StateBound_41412 : decide (StateBound design (855269 / 1000000 : Rat) (1232627 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
