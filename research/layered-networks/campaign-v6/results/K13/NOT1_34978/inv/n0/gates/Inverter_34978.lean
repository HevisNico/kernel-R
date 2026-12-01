import InverterInstanceTiming

/-! The kernel gate of inverter instance 34978 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_34978_K0 : Measures := ⟨(48041 / 100000 : Rat), (4887 / 10000 : Rat), (96911 / 200000 : Rat), (829 / 200000 : Rat), (37 / 250000 : Rat), (1013 / 25000 : Rat), (1217 / 200000 : Rat), (11597 / 1000000 : Rat), (10329 / 1000000 : Rat), (976841 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (128573 / 250000 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_34978_K3 : Measures := ⟨(48041 / 100000 : Rat), (4887 / 10000 : Rat), (96911 / 200000 : Rat), (829 / 200000 : Rat), (37 / 250000 : Rat), (1013 / 25000 : Rat), (1217 / 200000 : Rat), (11597 / 1000000 : Rat), (10329 / 1000000 : Rat), (976841 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (128573 / 250000 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_34978_K0 : check design m_34978_K0 k_K0 timing = true := by decide +kernel

theorem Order_34978_K0 : decide (Order design m_34978_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_34978_K0 : decide (SilenceBefore design m_34978_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_34978_K0 : decide (SilenceAfter design m_34978_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_34978_K0 : decide (FiringBefore design m_34978_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_34978_K0 : decide (FiringAfter design m_34978_K0 k_K0) = true := by decide +kernel
theorem Timing_34978_K0 : decide (Timing design m_34978_K0 timing) = true := by decide +kernel

theorem premises_34978_K0 : Premises design m_34978_K0 k_K0 timing := check_sound check_34978_K0

theorem inverterRead_34978_K0 : InverterRead timing (absentRead m_34978_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_34978_K0

theorem check_34978_K3 : check design m_34978_K3 k_K3 timing = true := by decide +kernel

theorem Order_34978_K3 : decide (Order design m_34978_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_34978_K3 : decide (SilenceBefore design m_34978_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_34978_K3 : decide (SilenceAfter design m_34978_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_34978_K3 : decide (FiringBefore design m_34978_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_34978_K3 : decide (FiringAfter design m_34978_K3 k_K3) = true := by decide +kernel
theorem Timing_34978_K3 : decide (Timing design m_34978_K3 timing) = true := by decide +kernel

theorem premises_34978_K3 : Premises design m_34978_K3 k_K3 timing := check_sound check_34978_K3

theorem inverterRead_34978_K3 : InverterRead timing (absentRead m_34978_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_34978_K3

theorem StateBound_34978 : decide (StateBound design (895447 / 1000000 : Rat) (606293 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
