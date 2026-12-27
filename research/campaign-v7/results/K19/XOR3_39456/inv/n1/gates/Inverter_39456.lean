import InverterInstanceTiming

/-! The kernel gate of inverter instance 39456 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_39456_K0 : Measures := ⟨(9613 / 20000 : Rat), (6109 / 12500 : Rat), (96937 / 200000 : Rat), (807 / 200000 : Rat), (79 / 500000 : Rat), (44093 / 1000000 : Rat), (6931 / 1000000 : Rat), (4673 / 250000 : Rat), (9387 / 1000000 : Rat), (196713 / 200000 : Rat), (251 / 250000 : Rat), (201 / 200000 : Rat), (512269 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_39456_K3 : Measures := ⟨(9613 / 20000 : Rat), (6109 / 12500 : Rat), (96937 / 200000 : Rat), (807 / 200000 : Rat), (79 / 500000 : Rat), (44093 / 1000000 : Rat), (6931 / 1000000 : Rat), (4673 / 250000 : Rat), (9387 / 1000000 : Rat), (196713 / 200000 : Rat), (251 / 250000 : Rat), (201 / 200000 : Rat), (512269 / 1000000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_39456_K0 : check design m_39456_K0 k_K0 timing = true := by decide +kernel

theorem Order_39456_K0 : decide (Order design m_39456_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_39456_K0 : decide (SilenceBefore design m_39456_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_39456_K0 : decide (SilenceAfter design m_39456_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_39456_K0 : decide (FiringBefore design m_39456_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_39456_K0 : decide (FiringAfter design m_39456_K0 k_K0) = true := by decide +kernel
theorem Timing_39456_K0 : decide (Timing design m_39456_K0 timing) = true := by decide +kernel

theorem premises_39456_K0 : Premises design m_39456_K0 k_K0 timing := check_sound check_39456_K0

theorem inverterRead_39456_K0 : InverterRead timing (absentRead m_39456_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_39456_K0

theorem check_39456_K3 : check design m_39456_K3 k_K3 timing = true := by decide +kernel

theorem Order_39456_K3 : decide (Order design m_39456_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_39456_K3 : decide (SilenceBefore design m_39456_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_39456_K3 : decide (SilenceAfter design m_39456_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_39456_K3 : decide (FiringBefore design m_39456_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_39456_K3 : decide (FiringAfter design m_39456_K3 k_K3) = true := by decide +kernel
theorem Timing_39456_K3 : decide (Timing design m_39456_K3 timing) = true := by decide +kernel

theorem premises_39456_K3 : Premises design m_39456_K3 k_K3 timing := check_sound check_39456_K3

theorem inverterRead_39456_K3 : InverterRead timing (absentRead m_39456_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_39456_K3

theorem StateBound_39456 : decide (StateBound design (450717 / 500000 : Rat) (1224949 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
