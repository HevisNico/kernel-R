import InverterInstanceTiming

/-! The kernel gate of inverter instance 75361 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_75361_K0 : Measures := ⟨(12027 / 25000 : Rat), (6109 / 12500 : Rat), (4849 / 10000 : Rat), (191 / 50000 : Rat), (157 / 1000000 : Rat), (13221 / 200000 : Rat), (4101 / 1000000 : Rat), (1233 / 50000 : Rat), (6737 / 250000 : Rat), (473437 / 500000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (100849 / 200000 : Rat), (9 / 50 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_75361_K3 : Measures := ⟨(12027 / 25000 : Rat), (6109 / 12500 : Rat), (4849 / 10000 : Rat), (191 / 50000 : Rat), (157 / 1000000 : Rat), (13221 / 200000 : Rat), (4101 / 1000000 : Rat), (1233 / 50000 : Rat), (6737 / 250000 : Rat), (473437 / 500000 : Rat), (999 / 1000000 : Rat), (1 / 1000 : Rat), (100849 / 200000 : Rat), (179 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_75361_K0 : check design m_75361_K0 k_K0 timing = true := by decide +kernel

theorem Order_75361_K0 : decide (Order design m_75361_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_75361_K0 : decide (SilenceBefore design m_75361_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_75361_K0 : decide (SilenceAfter design m_75361_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_75361_K0 : decide (FiringBefore design m_75361_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_75361_K0 : decide (FiringAfter design m_75361_K0 k_K0) = true := by decide +kernel
theorem Timing_75361_K0 : decide (Timing design m_75361_K0 timing) = true := by decide +kernel

theorem premises_75361_K0 : Premises design m_75361_K0 k_K0 timing := check_sound check_75361_K0

theorem inverterRead_75361_K0 : InverterRead timing (absentRead m_75361_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_75361_K0

theorem check_75361_K3 : check design m_75361_K3 k_K3 timing = true := by decide +kernel

theorem Order_75361_K3 : decide (Order design m_75361_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_75361_K3 : decide (SilenceBefore design m_75361_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_75361_K3 : decide (SilenceAfter design m_75361_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_75361_K3 : decide (FiringBefore design m_75361_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_75361_K3 : decide (FiringAfter design m_75361_K3 k_K3) = true := by decide +kernel
theorem Timing_75361_K3 : decide (Timing design m_75361_K3 timing) = true := by decide +kernel

theorem premises_75361_K3 : Premises design m_75361_K3 k_K3 timing := check_sound check_75361_K3

theorem inverterRead_75361_K3 : InverterRead timing (absentRead m_75361_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_75361_K3

theorem StateBound_75361 : decide (StateBound design (868039 / 1000000 : Rat) (622531 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
