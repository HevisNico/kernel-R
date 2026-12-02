import InverterInstanceTiming

/-! The kernel gate of inverter instance 80993 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_80993_K0 : Measures := ⟨(24033 / 50000 : Rat), (24439 / 50000 : Rat), (6059 / 12500 : Rat), (203 / 50000 : Rat), (161 / 1000000 : Rat), (22753 / 500000 : Rat), (853 / 500000 : Rat), (5043 / 200000 : Rat), (6523 / 1000000 : Rat), (440303 / 500000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (257959 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_80993_K3 : Measures := ⟨(24033 / 50000 : Rat), (24439 / 50000 : Rat), (6059 / 12500 : Rat), (203 / 50000 : Rat), (161 / 1000000 : Rat), (22753 / 500000 : Rat), (853 / 500000 : Rat), (5043 / 200000 : Rat), (6523 / 1000000 : Rat), (440303 / 500000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (257959 / 500000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_80993_K0 : check design m_80993_K0 k_K0 timing = true := by decide +kernel

theorem Order_80993_K0 : decide (Order design m_80993_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_80993_K0 : decide (SilenceBefore design m_80993_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_80993_K0 : decide (SilenceAfter design m_80993_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_80993_K0 : decide (FiringBefore design m_80993_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_80993_K0 : decide (FiringAfter design m_80993_K0 k_K0) = true := by decide +kernel
theorem Timing_80993_K0 : decide (Timing design m_80993_K0 timing) = true := by decide +kernel

theorem premises_80993_K0 : Premises design m_80993_K0 k_K0 timing := check_sound check_80993_K0

theorem inverterRead_80993_K0 : InverterRead timing (absentRead m_80993_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_80993_K0

theorem check_80993_K3 : check design m_80993_K3 k_K3 timing = true := by decide +kernel

theorem Order_80993_K3 : decide (Order design m_80993_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_80993_K3 : decide (SilenceBefore design m_80993_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_80993_K3 : decide (SilenceAfter design m_80993_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_80993_K3 : decide (FiringBefore design m_80993_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_80993_K3 : decide (FiringAfter design m_80993_K3 k_K3) = true := by decide +kernel
theorem Timing_80993_K3 : decide (Timing design m_80993_K3 timing) = true := by decide +kernel

theorem premises_80993_K3 : Premises design m_80993_K3 k_K3 timing := check_sound check_80993_K3

theorem inverterRead_80993_K3 : InverterRead timing (absentRead m_80993_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_80993_K3

theorem StateBound_80993 : decide (StateBound design (6457 / 8000 : Rat) (1227213 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
