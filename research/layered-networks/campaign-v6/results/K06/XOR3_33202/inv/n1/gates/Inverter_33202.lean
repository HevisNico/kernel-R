import InverterInstanceTiming

/-! The kernel gate of inverter instance 33202 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_33202_K0 : Measures := ⟨(24047 / 50000 : Rat), (391 / 800 : Rat), (96969 / 200000 : Rat), (781 / 200000 : Rat), (153 / 1000000 : Rat), (23659 / 500000 : Rat), (1407 / 200000 : Rat), (7963 / 1000000 : Rat), (21233 / 1000000 : Rat), (962923 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (31773 / 62500 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_33202_K3 : Measures := ⟨(24047 / 50000 : Rat), (391 / 800 : Rat), (96969 / 200000 : Rat), (781 / 200000 : Rat), (153 / 1000000 : Rat), (23659 / 500000 : Rat), (1407 / 200000 : Rat), (7963 / 1000000 : Rat), (21233 / 1000000 : Rat), (962923 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (31773 / 62500 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_33202_K0 : check design m_33202_K0 k_K0 timing = true := by decide +kernel

theorem Order_33202_K0 : decide (Order design m_33202_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_33202_K0 : decide (SilenceBefore design m_33202_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_33202_K0 : decide (SilenceAfter design m_33202_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_33202_K0 : decide (FiringBefore design m_33202_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_33202_K0 : decide (FiringAfter design m_33202_K0 k_K0) = true := by decide +kernel
theorem Timing_33202_K0 : decide (Timing design m_33202_K0 timing) = true := by decide +kernel

theorem premises_33202_K0 : Premises design m_33202_K0 k_K0 timing := check_sound check_33202_K0

theorem inverterRead_33202_K0 : InverterRead timing (absentRead m_33202_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33202_K0

theorem check_33202_K3 : check design m_33202_K3 k_K3 timing = true := by decide +kernel

theorem Order_33202_K3 : decide (Order design m_33202_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_33202_K3 : decide (SilenceBefore design m_33202_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_33202_K3 : decide (SilenceAfter design m_33202_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_33202_K3 : decide (FiringBefore design m_33202_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_33202_K3 : decide (FiringAfter design m_33202_K3 k_K3) = true := by decide +kernel
theorem Timing_33202_K3 : decide (Timing design m_33202_K3 timing) = true := by decide +kernel

theorem premises_33202_K3 : Premises design m_33202_K3 k_K3 timing := check_sound check_33202_K3

theorem inverterRead_33202_K3 : InverterRead timing (absentRead m_33202_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33202_K3

theorem StateBound_33202 : decide (StateBound design (882661 / 1000000 : Rat) (122993 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
