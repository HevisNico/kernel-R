import InverterInstanceTiming

/-! The kernel gate of inverter instance 74509 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_74509_K0 : Measures := ⟨(48067 / 100000 : Rat), (48869 / 100000 : Rat), (12117 / 25000 : Rat), (401 / 100000 : Rat), (73 / 500000 : Rat), (23013 / 500000 : Rat), (2379 / 1000000 : Rat), (16027 / 1000000 : Rat), (6789 / 1000000 : Rat), (485821 / 500000 : Rat), (253 / 250000 : Rat), (1013 / 1000000 : Rat), (128291 / 250000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_74509_K3 : Measures := ⟨(48067 / 100000 : Rat), (48869 / 100000 : Rat), (12117 / 25000 : Rat), (401 / 100000 : Rat), (73 / 500000 : Rat), (23013 / 500000 : Rat), (2379 / 1000000 : Rat), (16027 / 1000000 : Rat), (6789 / 1000000 : Rat), (485821 / 500000 : Rat), (253 / 250000 : Rat), (1013 / 1000000 : Rat), (128291 / 250000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_74509_K0 : check design m_74509_K0 k_K0 timing = true := by decide +kernel

theorem Order_74509_K0 : decide (Order design m_74509_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_74509_K0 : decide (SilenceBefore design m_74509_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_74509_K0 : decide (SilenceAfter design m_74509_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_74509_K0 : decide (FiringBefore design m_74509_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_74509_K0 : decide (FiringAfter design m_74509_K0 k_K0) = true := by decide +kernel
theorem Timing_74509_K0 : decide (Timing design m_74509_K0 timing) = true := by decide +kernel

theorem premises_74509_K0 : Premises design m_74509_K0 k_K0 timing := check_sound check_74509_K0

theorem inverterRead_74509_K0 : InverterRead timing (absentRead m_74509_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_74509_K0

theorem check_74509_K3 : check design m_74509_K3 k_K3 timing = true := by decide +kernel

theorem Order_74509_K3 : decide (Order design m_74509_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_74509_K3 : decide (SilenceBefore design m_74509_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_74509_K3 : decide (SilenceAfter design m_74509_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_74509_K3 : decide (FiringBefore design m_74509_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_74509_K3 : decide (FiringAfter design m_74509_K3 k_K3) = true := by decide +kernel
theorem Timing_74509_K3 : decide (Timing design m_74509_K3 timing) = true := by decide +kernel

theorem premises_74509_K3 : Premises design m_74509_K3 k_K3 timing := check_sound check_74509_K3

theorem inverterRead_74509_K3 : InverterRead timing (absentRead m_74509_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_74509_K3

theorem StateBound_74509 : decide (StateBound design (222679 / 250000 : Rat) (152969 / 125000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
