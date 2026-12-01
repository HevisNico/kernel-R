import InverterInstanceTiming

/-! The kernel gate of inverter instance 12272 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_12272_K0 : Measures := ⟨(12009 / 25000 : Rat), (4887 / 10000 : Rat), (48453 / 100000 : Rat), (417 / 100000 : Rat), (147 / 1000000 : Rat), (36867 / 1000000 : Rat), (1301 / 500000 : Rat), (2781 / 125000 : Rat), (279 / 125000 : Rat), (125683 / 125000 : Rat), (1003 / 1000000 : Rat), (251 / 250000 : Rat), (103093 / 200000 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_12272_K3 : Measures := ⟨(12009 / 25000 : Rat), (4887 / 10000 : Rat), (48453 / 100000 : Rat), (417 / 100000 : Rat), (147 / 1000000 : Rat), (36867 / 1000000 : Rat), (1301 / 500000 : Rat), (2781 / 125000 : Rat), (279 / 125000 : Rat), (125683 / 125000 : Rat), (1003 / 1000000 : Rat), (251 / 250000 : Rat), (103093 / 200000 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_12272_K0 : check design m_12272_K0 k_K0 timing = true := by decide +kernel

theorem Order_12272_K0 : decide (Order design m_12272_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_12272_K0 : decide (SilenceBefore design m_12272_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_12272_K0 : decide (SilenceAfter design m_12272_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_12272_K0 : decide (FiringBefore design m_12272_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_12272_K0 : decide (FiringAfter design m_12272_K0 k_K0) = true := by decide +kernel
theorem Timing_12272_K0 : decide (Timing design m_12272_K0 timing) = true := by decide +kernel

theorem premises_12272_K0 : Premises design m_12272_K0 k_K0 timing := check_sound check_12272_K0

theorem inverterRead_12272_K0 : InverterRead timing (absentRead m_12272_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12272_K0

theorem check_12272_K3 : check design m_12272_K3 k_K3 timing = true := by decide +kernel

theorem Order_12272_K3 : decide (Order design m_12272_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_12272_K3 : decide (SilenceBefore design m_12272_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_12272_K3 : decide (SilenceAfter design m_12272_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_12272_K3 : decide (FiringBefore design m_12272_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_12272_K3 : decide (FiringAfter design m_12272_K3 k_K3) = true := by decide +kernel
theorem Timing_12272_K3 : decide (Timing design m_12272_K3 timing) = true := by decide +kernel

theorem premises_12272_K3 : Premises design m_12272_K3 k_K3 timing := check_sound check_12272_K3

theorem inverterRead_12272_K3 : InverterRead timing (absentRead m_12272_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12272_K3

theorem StateBound_12272 : decide (StateBound design (921323 / 1000000 : Rat) (608717 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
