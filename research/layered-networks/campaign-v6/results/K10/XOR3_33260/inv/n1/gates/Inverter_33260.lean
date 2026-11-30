import InverterInstanceTiming

/-! The kernel gate of inverter instance 33260 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_33260_K0 : Measures := ⟨(12017 / 25000 : Rat), (4887 / 10000 : Rat), (48469 / 100000 : Rat), (401 / 100000 : Rat), (79 / 500000 : Rat), (4989 / 125000 : Rat), (4037 / 1000000 : Rat), (14397 / 1000000 : Rat), (12881 / 1000000 : Rat), (121229 / 125000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (102571 / 200000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_33260_K3 : Measures := ⟨(12017 / 25000 : Rat), (4887 / 10000 : Rat), (48469 / 100000 : Rat), (401 / 100000 : Rat), (79 / 500000 : Rat), (4989 / 125000 : Rat), (4037 / 1000000 : Rat), (14397 / 1000000 : Rat), (12881 / 1000000 : Rat), (121229 / 125000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (102571 / 200000 : Rat), (191 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_33260_K0 : check design m_33260_K0 k_K0 timing = true := by decide +kernel

theorem Order_33260_K0 : decide (Order design m_33260_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_33260_K0 : decide (SilenceBefore design m_33260_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_33260_K0 : decide (SilenceAfter design m_33260_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_33260_K0 : decide (FiringBefore design m_33260_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_33260_K0 : decide (FiringAfter design m_33260_K0 k_K0) = true := by decide +kernel
theorem Timing_33260_K0 : decide (Timing design m_33260_K0 timing) = true := by decide +kernel

theorem premises_33260_K0 : Premises design m_33260_K0 k_K0 timing := check_sound check_33260_K0

theorem inverterRead_33260_K0 : InverterRead timing (absentRead m_33260_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33260_K0

theorem check_33260_K3 : check design m_33260_K3 k_K3 timing = true := by decide +kernel

theorem Order_33260_K3 : decide (Order design m_33260_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_33260_K3 : decide (SilenceBefore design m_33260_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_33260_K3 : decide (SilenceAfter design m_33260_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_33260_K3 : decide (FiringBefore design m_33260_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_33260_K3 : decide (FiringAfter design m_33260_K3 k_K3) = true := by decide +kernel
theorem Timing_33260_K3 : decide (Timing design m_33260_K3 timing) = true := by decide +kernel

theorem premises_33260_K3 : Premises design m_33260_K3 k_K3 timing := check_sound check_33260_K3

theorem inverterRead_33260_K3 : InverterRead timing (absentRead m_33260_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33260_K3

theorem StateBound_33260 : decide (StateBound design (444529 / 500000 : Rat) (304163 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
