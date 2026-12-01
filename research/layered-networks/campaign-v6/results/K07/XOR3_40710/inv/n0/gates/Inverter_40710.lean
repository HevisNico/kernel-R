import InverterInstanceTiming

/-! The kernel gate of inverter instance 40710 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_40710_K0 : Measures := ⟨(24041 / 50000 : Rat), (48879 / 100000 : Rat), (96961 / 200000 : Rat), (797 / 200000 : Rat), (143 / 1000000 : Rat), (39649 / 1000000 : Rat), (273 / 62500 : Rat), (12347 / 1000000 : Rat), (117 / 250000 : Rat), (462377 / 500000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (515213 / 1000000 : Rat), (49 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_40710_K3 : Measures := ⟨(24041 / 50000 : Rat), (48879 / 100000 : Rat), (96961 / 200000 : Rat), (797 / 200000 : Rat), (143 / 1000000 : Rat), (39649 / 1000000 : Rat), (273 / 62500 : Rat), (12347 / 1000000 : Rat), (117 / 250000 : Rat), (462377 / 500000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (515213 / 1000000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_40710_K0 : check design m_40710_K0 k_K0 timing = true := by decide +kernel

theorem Order_40710_K0 : decide (Order design m_40710_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_40710_K0 : decide (SilenceBefore design m_40710_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_40710_K0 : decide (SilenceAfter design m_40710_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_40710_K0 : decide (FiringBefore design m_40710_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_40710_K0 : decide (FiringAfter design m_40710_K0 k_K0) = true := by decide +kernel
theorem Timing_40710_K0 : decide (Timing design m_40710_K0 timing) = true := by decide +kernel

theorem premises_40710_K0 : Premises design m_40710_K0 k_K0 timing := check_sound check_40710_K0

theorem inverterRead_40710_K0 : InverterRead timing (absentRead m_40710_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_40710_K0

theorem check_40710_K3 : check design m_40710_K3 k_K3 timing = true := by decide +kernel

theorem Order_40710_K3 : decide (Order design m_40710_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_40710_K3 : decide (SilenceBefore design m_40710_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_40710_K3 : decide (SilenceAfter design m_40710_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_40710_K3 : decide (FiringBefore design m_40710_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_40710_K3 : decide (FiringAfter design m_40710_K3 k_K3) = true := by decide +kernel
theorem Timing_40710_K3 : decide (Timing design m_40710_K3 timing) = true := by decide +kernel

theorem premises_40710_K3 : Premises design m_40710_K3 k_K3 timing := check_sound check_40710_K3

theorem inverterRead_40710_K3 : InverterRead timing (absentRead m_40710_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_40710_K3

theorem StateBound_40710 : decide (StateBound design (423851 / 500000 : Rat) (305421 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
