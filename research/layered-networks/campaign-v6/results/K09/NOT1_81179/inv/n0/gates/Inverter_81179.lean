import InverterInstanceTiming

/-! The kernel gate of inverter instance 81179 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_81179_K0 : Measures := ⟨(24033 / 50000 : Rat), (6109 / 12500 : Rat), (48469 / 100000 : Rat), (403 / 100000 : Rat), (161 / 1000000 : Rat), (45273 / 1000000 : Rat), (1117 / 250000 : Rat), (20453 / 1000000 : Rat), (5257 / 1000000 : Rat), (926241 / 1000000 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (8062 / 15625 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_81179_K3 : Measures := ⟨(24033 / 50000 : Rat), (6109 / 12500 : Rat), (48469 / 100000 : Rat), (403 / 100000 : Rat), (161 / 1000000 : Rat), (45273 / 1000000 : Rat), (1117 / 250000 : Rat), (20453 / 1000000 : Rat), (5257 / 1000000 : Rat), (926241 / 1000000 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (8062 / 15625 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_81179_K0 : check design m_81179_K0 k_K0 timing = true := by decide +kernel

theorem Order_81179_K0 : decide (Order design m_81179_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_81179_K0 : decide (SilenceBefore design m_81179_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_81179_K0 : decide (SilenceAfter design m_81179_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_81179_K0 : decide (FiringBefore design m_81179_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_81179_K0 : decide (FiringAfter design m_81179_K0 k_K0) = true := by decide +kernel
theorem Timing_81179_K0 : decide (Timing design m_81179_K0 timing) = true := by decide +kernel

theorem premises_81179_K0 : Premises design m_81179_K0 k_K0 timing := check_sound check_81179_K0

theorem inverterRead_81179_K0 : InverterRead timing (absentRead m_81179_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81179_K0

theorem check_81179_K3 : check design m_81179_K3 k_K3 timing = true := by decide +kernel

theorem Order_81179_K3 : decide (Order design m_81179_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_81179_K3 : decide (SilenceBefore design m_81179_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_81179_K3 : decide (SilenceAfter design m_81179_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_81179_K3 : decide (FiringBefore design m_81179_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_81179_K3 : decide (FiringAfter design m_81179_K3 k_K3) = true := by decide +kernel
theorem Timing_81179_K3 : decide (Timing design m_81179_K3 timing) = true := by decide +kernel

theorem premises_81179_K3 : Premises design m_81179_K3 k_K3 timing := check_sound check_81179_K3

theorem inverterRead_81179_K3 : InverterRead timing (absentRead m_81179_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_81179_K3

theorem StateBound_81179 : decide (StateBound design (169831 / 200000 : Rat) (245117 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
