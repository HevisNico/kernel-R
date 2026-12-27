import InverterInstanceTiming

/-! The kernel gate of inverter instance 24841 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_24841_K0 : Measures := ⟨(12009 / 25000 : Rat), (48873 / 100000 : Rat), (96909 / 200000 : Rat), (837 / 200000 : Rat), (141 / 1000000 : Rat), (45909 / 1000000 : Rat), (3883 / 1000000 : Rat), (1161 / 125000 : Rat), (14303 / 1000000 : Rat), (469829 / 500000 : Rat), (993 / 1000000 : Rat), (497 / 500000 : Rat), (102133 / 200000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_24841_K3 : Measures := ⟨(12009 / 25000 : Rat), (48873 / 100000 : Rat), (96909 / 200000 : Rat), (837 / 200000 : Rat), (141 / 1000000 : Rat), (45909 / 1000000 : Rat), (3883 / 1000000 : Rat), (1161 / 125000 : Rat), (14303 / 1000000 : Rat), (469829 / 500000 : Rat), (993 / 1000000 : Rat), (497 / 500000 : Rat), (102133 / 200000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_24841_K0 : check design m_24841_K0 k_K0 timing = true := by decide +kernel

theorem Order_24841_K0 : decide (Order design m_24841_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_24841_K0 : decide (SilenceBefore design m_24841_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_24841_K0 : decide (SilenceAfter design m_24841_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_24841_K0 : decide (FiringBefore design m_24841_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_24841_K0 : decide (FiringAfter design m_24841_K0 k_K0) = true := by decide +kernel
theorem Timing_24841_K0 : decide (Timing design m_24841_K0 timing) = true := by decide +kernel

theorem premises_24841_K0 : Premises design m_24841_K0 k_K0 timing := check_sound check_24841_K0

theorem inverterRead_24841_K0 : InverterRead timing (absentRead m_24841_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_24841_K0

theorem check_24841_K3 : check design m_24841_K3 k_K3 timing = true := by decide +kernel

theorem Order_24841_K3 : decide (Order design m_24841_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_24841_K3 : decide (SilenceBefore design m_24841_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_24841_K3 : decide (SilenceAfter design m_24841_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_24841_K3 : decide (FiringBefore design m_24841_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_24841_K3 : decide (FiringAfter design m_24841_K3 k_K3) = true := by decide +kernel
theorem Timing_24841_K3 : decide (Timing design m_24841_K3 timing) = true := by decide +kernel

theorem premises_24841_K3 : Premises design m_24841_K3 k_K3 timing := check_sound check_24841_K3

theorem inverterRead_24841_K3 : InverterRead timing (absentRead m_24841_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_24841_K3

theorem StateBound_24841 : decide (StateBound design (861429 / 1000000 : Rat) (1226631 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
