import InverterInstanceTiming

/-! The kernel gate of inverter instance 36239 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_36239_K0 : Measures := ⟨(48089 / 100000 : Rat), (6109 / 12500 : Rat), (96961 / 200000 : Rat), (783 / 200000 : Rat), (17 / 125000 : Rat), (70549 / 1000000 : Rat), (851 / 200000 : Rat), (3797 / 200000 : Rat), (17663 / 1000000 : Rat), (468287 / 500000 : Rat), (497 / 500000 : Rat), (199 / 200000 : Rat), (126459 / 250000 : Rat), (91 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_36239_K3 : Measures := ⟨(48089 / 100000 : Rat), (6109 / 12500 : Rat), (96961 / 200000 : Rat), (783 / 200000 : Rat), (17 / 125000 : Rat), (70549 / 1000000 : Rat), (851 / 200000 : Rat), (3797 / 200000 : Rat), (17663 / 1000000 : Rat), (468287 / 500000 : Rat), (497 / 500000 : Rat), (199 / 200000 : Rat), (126459 / 250000 : Rat), (181 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_36239_K0 : check design m_36239_K0 k_K0 timing = true := by decide +kernel

theorem Order_36239_K0 : decide (Order design m_36239_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_36239_K0 : decide (SilenceBefore design m_36239_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_36239_K0 : decide (SilenceAfter design m_36239_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_36239_K0 : decide (FiringBefore design m_36239_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_36239_K0 : decide (FiringAfter design m_36239_K0 k_K0) = true := by decide +kernel
theorem Timing_36239_K0 : decide (Timing design m_36239_K0 timing) = true := by decide +kernel

theorem premises_36239_K0 : Premises design m_36239_K0 k_K0 timing := check_sound check_36239_K0

theorem inverterRead_36239_K0 : InverterRead timing (absentRead m_36239_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36239_K0

theorem check_36239_K3 : check design m_36239_K3 k_K3 timing = true := by decide +kernel

theorem Order_36239_K3 : decide (Order design m_36239_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_36239_K3 : decide (SilenceBefore design m_36239_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_36239_K3 : decide (SilenceAfter design m_36239_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_36239_K3 : decide (FiringBefore design m_36239_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_36239_K3 : decide (FiringAfter design m_36239_K3 k_K3) = true := by decide +kernel
theorem Timing_36239_K3 : decide (Timing design m_36239_K3 timing) = true := by decide +kernel

theorem premises_36239_K3 : Premises design m_36239_K3 k_K3 timing := check_sound check_36239_K3

theorem inverterRead_36239_K3 : InverterRead timing (absentRead m_36239_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36239_K3

theorem StateBound_36239 : decide (StateBound design (42929 / 50000 : Rat) (1249307 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
