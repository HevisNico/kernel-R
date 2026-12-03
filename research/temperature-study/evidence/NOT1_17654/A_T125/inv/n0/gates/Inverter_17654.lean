import InverterInstanceTiming

/-! The kernel gate of inverter instance 17654 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_17654_K0 : Measures := ⟨(48189 / 100000 : Rat), (24233 / 50000 : Rat), (19331 / 40000 : Rat), (277 / 200000 : Rat), (11 / 25000 : Rat), (6939 / 125000 : Rat), (697 / 250000 : Rat), (10643 / 1000000 : Rat), (359 / 12500 : Rat), (459021 / 500000 : Rat), (61 / 62500 : Rat), (977 / 1000000 : Rat), (31521 / 62500 : Rat), (93 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_17654_K3 : Measures := ⟨(48189 / 100000 : Rat), (24233 / 50000 : Rat), (19331 / 40000 : Rat), (277 / 200000 : Rat), (11 / 25000 : Rat), (6939 / 125000 : Rat), (697 / 250000 : Rat), (10643 / 1000000 : Rat), (359 / 12500 : Rat), (459021 / 500000 : Rat), (61 / 62500 : Rat), (977 / 1000000 : Rat), (31521 / 62500 : Rat), (37 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_17654_K0 : check design m_17654_K0 k_K0 timing = true := by decide +kernel

theorem Order_17654_K0 : decide (Order design m_17654_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_17654_K0 : decide (SilenceBefore design m_17654_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_17654_K0 : decide (SilenceAfter design m_17654_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_17654_K0 : decide (FiringBefore design m_17654_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_17654_K0 : decide (FiringAfter design m_17654_K0 k_K0) = true := by decide +kernel
theorem Timing_17654_K0 : decide (Timing design m_17654_K0 timing) = true := by decide +kernel

theorem premises_17654_K0 : Premises design m_17654_K0 k_K0 timing := check_sound check_17654_K0

theorem inverterRead_17654_K0 : InverterRead timing (absentRead m_17654_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_17654_K0

theorem check_17654_K3 : check design m_17654_K3 k_K3 timing = true := by decide +kernel

theorem Order_17654_K3 : decide (Order design m_17654_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_17654_K3 : decide (SilenceBefore design m_17654_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_17654_K3 : decide (SilenceAfter design m_17654_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_17654_K3 : decide (FiringBefore design m_17654_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_17654_K3 : decide (FiringAfter design m_17654_K3 k_K3) = true := by decide +kernel
theorem Timing_17654_K3 : decide (Timing design m_17654_K3 timing) = true := by decide +kernel

theorem premises_17654_K3 : Premises design m_17654_K3 k_K3 timing := check_sound check_17654_K3

theorem inverterRead_17654_K3 : InverterRead timing (absentRead m_17654_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_17654_K3

theorem StateBound_17654 : decide (StateBound design (834759 / 1000000 : Rat) (123803 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
