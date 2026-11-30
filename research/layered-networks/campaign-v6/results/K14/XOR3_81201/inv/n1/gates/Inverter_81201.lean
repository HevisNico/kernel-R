import InverterInstanceTiming

/-! The kernel gate of inverter instance 81201 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_81201_K0 : Measures := ⟨(24021 / 50000 : Rat), (24439 / 50000 : Rat), (2423 / 5000 : Rat), (209 / 50000 : Rat), (171 / 1000000 : Rat), (39373 / 1000000 : Rat), (4007 / 1000000 : Rat), (2219 / 125000 : Rat), (21587 / 1000000 : Rat), (912831 / 1000000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (521533 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_81201_K3 : Measures := ⟨(24021 / 50000 : Rat), (24439 / 50000 : Rat), (2423 / 5000 : Rat), (209 / 50000 : Rat), (171 / 1000000 : Rat), (39373 / 1000000 : Rat), (4007 / 1000000 : Rat), (2219 / 125000 : Rat), (21587 / 1000000 : Rat), (912831 / 1000000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (521533 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_81201_K0 : check design m_81201_K0 k_K0 timing = true := by decide +kernel

theorem Order_81201_K0 : decide (Order design m_81201_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_81201_K0 : decide (SilenceBefore design m_81201_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_81201_K0 : decide (SilenceAfter design m_81201_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_81201_K0 : decide (FiringBefore design m_81201_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_81201_K0 : decide (FiringAfter design m_81201_K0 k_K0) = true := by decide +kernel
theorem Timing_81201_K0 : decide (Timing design m_81201_K0 timing) = true := by decide +kernel

theorem premises_81201_K0 : Premises design m_81201_K0 k_K0 timing := check_sound check_81201_K0

theorem inverterRead_81201_K0 : InverterRead timing (absentRead m_81201_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81201_K0

theorem check_81201_K3 : check design m_81201_K3 k_K3 timing = true := by decide +kernel

theorem Order_81201_K3 : decide (Order design m_81201_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_81201_K3 : decide (SilenceBefore design m_81201_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_81201_K3 : decide (SilenceAfter design m_81201_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_81201_K3 : decide (FiringBefore design m_81201_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_81201_K3 : decide (FiringAfter design m_81201_K3 k_K3) = true := by decide +kernel
theorem Timing_81201_K3 : decide (Timing design m_81201_K3 timing) = true := by decide +kernel

theorem premises_81201_K3 : Premises design m_81201_K3 k_K3 timing := check_sound check_81201_K3

theorem inverterRead_81201_K3 : InverterRead timing (absentRead m_81201_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81201_K3

theorem StateBound_81201 : decide (StateBound design (418401 / 500000 : Rat) (1218071 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
