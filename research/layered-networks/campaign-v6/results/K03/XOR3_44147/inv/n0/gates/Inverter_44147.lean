import InverterInstanceTiming

/-! The kernel gate of inverter instance 44147 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_44147_K0 : Measures := ⟨(4801 / 10000 : Rat), (48877 / 100000 : Rat), (96887 / 200000 : Rat), (867 / 200000 : Rat), (17 / 100000 : Rat), (38191 / 1000000 : Rat), (5523 / 1000000 : Rat), (5323 / 500000 : Rat), (1617 / 500000 : Rat), (29571 / 31250 : Rat), (1001 / 1000000 : Rat), (501 / 500000 : Rat), (515747 / 1000000 : Rat), (49 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_44147_K3 : Measures := ⟨(4801 / 10000 : Rat), (48877 / 100000 : Rat), (96887 / 200000 : Rat), (867 / 200000 : Rat), (17 / 100000 : Rat), (38191 / 1000000 : Rat), (5523 / 1000000 : Rat), (5323 / 500000 : Rat), (1617 / 500000 : Rat), (29571 / 31250 : Rat), (1001 / 1000000 : Rat), (501 / 500000 : Rat), (515747 / 1000000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_44147_K0 : check design m_44147_K0 k_K0 timing = true := by decide +kernel

theorem Order_44147_K0 : decide (Order design m_44147_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_44147_K0 : decide (SilenceBefore design m_44147_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_44147_K0 : decide (SilenceAfter design m_44147_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_44147_K0 : decide (FiringBefore design m_44147_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_44147_K0 : decide (FiringAfter design m_44147_K0 k_K0) = true := by decide +kernel
theorem Timing_44147_K0 : decide (Timing design m_44147_K0 timing) = true := by decide +kernel

theorem premises_44147_K0 : Premises design m_44147_K0 k_K0 timing := check_sound check_44147_K0

theorem inverterRead_44147_K0 : InverterRead timing (absentRead m_44147_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_44147_K0

theorem check_44147_K3 : check design m_44147_K3 k_K3 timing = true := by decide +kernel

theorem Order_44147_K3 : decide (Order design m_44147_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_44147_K3 : decide (SilenceBefore design m_44147_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_44147_K3 : decide (SilenceAfter design m_44147_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_44147_K3 : decide (FiringBefore design m_44147_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_44147_K3 : decide (FiringAfter design m_44147_K3 k_K3) = true := by decide +kernel
theorem Timing_44147_K3 : decide (Timing design m_44147_K3 timing) = true := by decide +kernel

theorem premises_44147_K3 : Premises design m_44147_K3 k_K3 timing := check_sound check_44147_K3

theorem inverterRead_44147_K3 : InverterRead timing (absentRead m_44147_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_44147_K3

theorem StateBound_44147 : decide (StateBound design (867437 / 1000000 : Rat) (1214589 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
