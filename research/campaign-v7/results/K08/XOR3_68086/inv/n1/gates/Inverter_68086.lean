import InverterInstanceTiming

/-! The kernel gate of inverter instance 68086 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_68086_K0 : Measures := ⟨(24011 / 50000 : Rat), (48877 / 100000 : Rat), (96899 / 200000 : Rat), (171 / 40000 : Rat), (37 / 250000 : Rat), (59729 / 1000000 : Rat), (1817 / 500000 : Rat), (10121 / 1000000 : Rat), (3477 / 250000 : Rat), (472757 / 500000 : Rat), (1039 / 1000000 : Rat), (13 / 12500 : Rat), (525939 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_68086_K3 : Measures := ⟨(24011 / 50000 : Rat), (48877 / 100000 : Rat), (96899 / 200000 : Rat), (171 / 40000 : Rat), (37 / 250000 : Rat), (59729 / 1000000 : Rat), (1817 / 500000 : Rat), (10121 / 1000000 : Rat), (3477 / 250000 : Rat), (472757 / 500000 : Rat), (1039 / 1000000 : Rat), (13 / 12500 : Rat), (525939 / 1000000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_68086_K0 : check design m_68086_K0 k_K0 timing = true := by decide +kernel

theorem Order_68086_K0 : decide (Order design m_68086_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_68086_K0 : decide (SilenceBefore design m_68086_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_68086_K0 : decide (SilenceAfter design m_68086_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_68086_K0 : decide (FiringBefore design m_68086_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_68086_K0 : decide (FiringAfter design m_68086_K0 k_K0) = true := by decide +kernel
theorem Timing_68086_K0 : decide (Timing design m_68086_K0 timing) = true := by decide +kernel

theorem premises_68086_K0 : Premises design m_68086_K0 k_K0 timing := check_sound check_68086_K0

theorem inverterRead_68086_K0 : InverterRead timing (absentRead m_68086_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_68086_K0

theorem check_68086_K3 : check design m_68086_K3 k_K3 timing = true := by decide +kernel

theorem Order_68086_K3 : decide (Order design m_68086_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_68086_K3 : decide (SilenceBefore design m_68086_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_68086_K3 : decide (SilenceAfter design m_68086_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_68086_K3 : decide (FiringBefore design m_68086_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_68086_K3 : decide (FiringAfter design m_68086_K3 k_K3) = true := by decide +kernel
theorem Timing_68086_K3 : decide (Timing design m_68086_K3 timing) = true := by decide +kernel

theorem premises_68086_K3 : Premises design m_68086_K3 k_K3 timing := check_sound check_68086_K3

theorem inverterRead_68086_K3 : InverterRead timing (absentRead m_68086_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_68086_K3

theorem StateBound_68086 : decide (StateBound design (216679 / 250000 : Rat) (1185569 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
