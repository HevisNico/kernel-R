import InverterInstanceTiming

/-! The kernel gate of inverter instance 48696 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_48696_K0 : Measures := ⟨(961 / 2000 : Rat), (24437 / 50000 : Rat), (24231 / 50000 : Rat), (103 / 25000 : Rat), (73 / 500000 : Rat), (2469 / 62500 : Rat), (867 / 200000 : Rat), (2169 / 125000 : Rat), (1417 / 125000 : Rat), (954071 / 1000000 : Rat), (509 / 500000 : Rat), (1019 / 1000000 : Rat), (519809 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_48696_K3 : Measures := ⟨(961 / 2000 : Rat), (24437 / 50000 : Rat), (24231 / 50000 : Rat), (103 / 25000 : Rat), (73 / 500000 : Rat), (2469 / 62500 : Rat), (867 / 200000 : Rat), (2169 / 125000 : Rat), (1417 / 125000 : Rat), (954071 / 1000000 : Rat), (509 / 500000 : Rat), (1019 / 1000000 : Rat), (519809 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_48696_K0 : check design m_48696_K0 k_K0 timing = true := by decide +kernel

theorem Order_48696_K0 : decide (Order design m_48696_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_48696_K0 : decide (SilenceBefore design m_48696_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_48696_K0 : decide (SilenceAfter design m_48696_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_48696_K0 : decide (FiringBefore design m_48696_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_48696_K0 : decide (FiringAfter design m_48696_K0 k_K0) = true := by decide +kernel
theorem Timing_48696_K0 : decide (Timing design m_48696_K0 timing) = true := by decide +kernel

theorem premises_48696_K0 : Premises design m_48696_K0 k_K0 timing := check_sound check_48696_K0

theorem inverterRead_48696_K0 : InverterRead timing (absentRead m_48696_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_48696_K0

theorem check_48696_K3 : check design m_48696_K3 k_K3 timing = true := by decide +kernel

theorem Order_48696_K3 : decide (Order design m_48696_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_48696_K3 : decide (SilenceBefore design m_48696_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_48696_K3 : decide (SilenceAfter design m_48696_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_48696_K3 : decide (FiringBefore design m_48696_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_48696_K3 : decide (FiringAfter design m_48696_K3 k_K3) = true := by decide +kernel
theorem Timing_48696_K3 : decide (Timing design m_48696_K3 timing) = true := by decide +kernel

theorem premises_48696_K3 : Premises design m_48696_K3 k_K3 timing := check_sound check_48696_K3

theorem inverterRead_48696_K3 : InverterRead timing (absentRead m_48696_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_48696_K3

theorem StateBound_48696 : decide (StateBound design (874501 / 1000000 : Rat) (242619 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
