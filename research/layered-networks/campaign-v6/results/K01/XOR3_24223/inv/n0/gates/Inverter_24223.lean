import InverterInstanceTiming

/-! The kernel gate of inverter instance 24223 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_24223_K0 : Measures := ⟨(6011 / 12500 : Rat), (48879 / 100000 : Rat), (96967 / 200000 : Rat), (791 / 200000 : Rat), (157 / 1000000 : Rat), (61601 / 1000000 : Rat), (4139 / 1000000 : Rat), (3037 / 250000 : Rat), (1667 / 500000 : Rat), (228221 / 250000 : Rat), (501 / 500000 : Rat), (1003 / 1000000 : Rat), (511919 / 1000000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_24223_K3 : Measures := ⟨(6011 / 12500 : Rat), (48879 / 100000 : Rat), (96967 / 200000 : Rat), (791 / 200000 : Rat), (157 / 1000000 : Rat), (61601 / 1000000 : Rat), (4139 / 1000000 : Rat), (3037 / 250000 : Rat), (1667 / 500000 : Rat), (228221 / 250000 : Rat), (501 / 500000 : Rat), (1003 / 1000000 : Rat), (511919 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_24223_K0 : check design m_24223_K0 k_K0 timing = true := by decide +kernel

theorem Order_24223_K0 : decide (Order design m_24223_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_24223_K0 : decide (SilenceBefore design m_24223_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_24223_K0 : decide (SilenceAfter design m_24223_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_24223_K0 : decide (FiringBefore design m_24223_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_24223_K0 : decide (FiringAfter design m_24223_K0 k_K0) = true := by decide +kernel
theorem Timing_24223_K0 : decide (Timing design m_24223_K0 timing) = true := by decide +kernel

theorem premises_24223_K0 : Premises design m_24223_K0 k_K0 timing := check_sound check_24223_K0

theorem inverterRead_24223_K0 : InverterRead timing (absentRead m_24223_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_24223_K0

theorem check_24223_K3 : check design m_24223_K3 k_K3 timing = true := by decide +kernel

theorem Order_24223_K3 : decide (Order design m_24223_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_24223_K3 : decide (SilenceBefore design m_24223_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_24223_K3 : decide (SilenceAfter design m_24223_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_24223_K3 : decide (FiringBefore design m_24223_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_24223_K3 : decide (FiringAfter design m_24223_K3 k_K3) = true := by decide +kernel
theorem Timing_24223_K3 : decide (Timing design m_24223_K3 timing) = true := by decide +kernel

theorem premises_24223_K3 : Premises design m_24223_K3 k_K3 timing := check_sound check_24223_K3

theorem inverterRead_24223_K3 : InverterRead timing (absentRead m_24223_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_24223_K3

theorem StateBound_24223 : decide (StateBound design (836767 / 1000000 : Rat) (1244813 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
