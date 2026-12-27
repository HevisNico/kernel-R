import InverterInstanceTiming

/-! The kernel gate of inverter instance 30093 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_30093_K0 : Measures := ⟨(6003 / 12500 : Rat), (48877 / 100000 : Rat), (96901 / 200000 : Rat), (853 / 200000 : Rat), (31 / 200000 : Rat), (36993 / 1000000 : Rat), (5783 / 1000000 : Rat), (1177 / 50000 : Rat), (25257 / 1000000 : Rat), (481383 / 500000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (52249 / 100000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_30093_K3 : Measures := ⟨(6003 / 12500 : Rat), (48877 / 100000 : Rat), (96901 / 200000 : Rat), (853 / 200000 : Rat), (31 / 200000 : Rat), (36993 / 1000000 : Rat), (5783 / 1000000 : Rat), (1177 / 50000 : Rat), (25257 / 1000000 : Rat), (481383 / 500000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (52249 / 100000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_30093_K0 : check design m_30093_K0 k_K0 timing = true := by decide +kernel

theorem Order_30093_K0 : decide (Order design m_30093_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_30093_K0 : decide (SilenceBefore design m_30093_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_30093_K0 : decide (SilenceAfter design m_30093_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_30093_K0 : decide (FiringBefore design m_30093_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_30093_K0 : decide (FiringAfter design m_30093_K0 k_K0) = true := by decide +kernel
theorem Timing_30093_K0 : decide (Timing design m_30093_K0 timing) = true := by decide +kernel

theorem premises_30093_K0 : Premises design m_30093_K0 k_K0 timing := check_sound check_30093_K0

theorem inverterRead_30093_K0 : InverterRead timing (absentRead m_30093_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_30093_K0

theorem check_30093_K3 : check design m_30093_K3 k_K3 timing = true := by decide +kernel

theorem Order_30093_K3 : decide (Order design m_30093_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_30093_K3 : decide (SilenceBefore design m_30093_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_30093_K3 : decide (SilenceAfter design m_30093_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_30093_K3 : decide (FiringBefore design m_30093_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_30093_K3 : decide (FiringAfter design m_30093_K3 k_K3) = true := by decide +kernel
theorem Timing_30093_K3 : decide (Timing design m_30093_K3 timing) = true := by decide +kernel

theorem premises_30093_K3 : Premises design m_30093_K3 k_K3 timing := check_sound check_30093_K3

theorem inverterRead_30093_K3 : InverterRead timing (absentRead m_30093_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_30093_K3

theorem StateBound_30093 : decide (StateBound design (13787 / 15625 : Rat) (12181 / 10000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
