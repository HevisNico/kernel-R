import InverterInstanceTiming

/-! The kernel gate of inverter instance 23288 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_23288_K0 : Measures := ⟨(1201 / 2500 : Rat), (48871 / 100000 : Rat), (96911 / 200000 : Rat), (831 / 200000 : Rat), (133 / 1000000 : Rat), (48271 / 1000000 : Rat), (4049 / 1000000 : Rat), (22503 / 1000000 : Rat), (3423 / 125000 : Rat), (196627 / 200000 : Rat), (127 / 125000 : Rat), (1017 / 1000000 : Rat), (520689 / 1000000 : Rat), (23 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_23288_K3 : Measures := ⟨(1201 / 2500 : Rat), (48871 / 100000 : Rat), (96911 / 200000 : Rat), (831 / 200000 : Rat), (133 / 1000000 : Rat), (48271 / 1000000 : Rat), (4049 / 1000000 : Rat), (22503 / 1000000 : Rat), (3423 / 125000 : Rat), (196627 / 200000 : Rat), (127 / 125000 : Rat), (1017 / 1000000 : Rat), (520689 / 1000000 : Rat), (183 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_23288_K0 : check design m_23288_K0 k_K0 timing = true := by decide +kernel

theorem Order_23288_K0 : decide (Order design m_23288_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_23288_K0 : decide (SilenceBefore design m_23288_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_23288_K0 : decide (SilenceAfter design m_23288_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_23288_K0 : decide (FiringBefore design m_23288_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_23288_K0 : decide (FiringAfter design m_23288_K0 k_K0) = true := by decide +kernel
theorem Timing_23288_K0 : decide (Timing design m_23288_K0 timing) = true := by decide +kernel

theorem premises_23288_K0 : Premises design m_23288_K0 k_K0 timing := check_sound check_23288_K0

theorem inverterRead_23288_K0 : InverterRead timing (absentRead m_23288_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_23288_K0

theorem check_23288_K3 : check design m_23288_K3 k_K3 timing = true := by decide +kernel

theorem Order_23288_K3 : decide (Order design m_23288_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_23288_K3 : decide (SilenceBefore design m_23288_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_23288_K3 : decide (SilenceAfter design m_23288_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_23288_K3 : decide (FiringBefore design m_23288_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_23288_K3 : decide (FiringAfter design m_23288_K3 k_K3) = true := by decide +kernel
theorem Timing_23288_K3 : decide (Timing design m_23288_K3 timing) = true := by decide +kernel

theorem premises_23288_K3 : Premises design m_23288_K3 k_K3 timing := check_sound check_23288_K3

theorem inverterRead_23288_K3 : InverterRead timing (absentRead m_23288_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_23288_K3

theorem StateBound_23288 : decide (StateBound design (450527 / 500000 : Rat) (123037 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
