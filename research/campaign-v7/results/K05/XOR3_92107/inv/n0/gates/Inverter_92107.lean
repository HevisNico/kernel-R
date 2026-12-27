import InverterInstanceTiming

/-! The kernel gate of inverter instance 92107 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_92107_K0 : Measures := ⟨(48059 / 100000 : Rat), (48873 / 100000 : Rat), (24233 / 50000 : Rat), (407 / 100000 : Rat), (141 / 1000000 : Rat), (40781 / 1000000 : Rat), (6123 / 1000000 : Rat), (14437 / 1000000 : Rat), (25551 / 1000000 : Rat), (957281 / 1000000 : Rat), (497 / 500000 : Rat), (199 / 200000 : Rat), (20359 / 40000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_92107_K3 : Measures := ⟨(48059 / 100000 : Rat), (48873 / 100000 : Rat), (24233 / 50000 : Rat), (407 / 100000 : Rat), (141 / 1000000 : Rat), (40781 / 1000000 : Rat), (6123 / 1000000 : Rat), (14437 / 1000000 : Rat), (25551 / 1000000 : Rat), (957281 / 1000000 : Rat), (497 / 500000 : Rat), (199 / 200000 : Rat), (20359 / 40000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_92107_K0 : check design m_92107_K0 k_K0 timing = true := by decide +kernel

theorem Order_92107_K0 : decide (Order design m_92107_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_92107_K0 : decide (SilenceBefore design m_92107_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_92107_K0 : decide (SilenceAfter design m_92107_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_92107_K0 : decide (FiringBefore design m_92107_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_92107_K0 : decide (FiringAfter design m_92107_K0 k_K0) = true := by decide +kernel
theorem Timing_92107_K0 : decide (Timing design m_92107_K0 timing) = true := by decide +kernel

theorem premises_92107_K0 : Premises design m_92107_K0 k_K0 timing := check_sound check_92107_K0

theorem inverterRead_92107_K0 : InverterRead timing (absentRead m_92107_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_92107_K0

theorem check_92107_K3 : check design m_92107_K3 k_K3 timing = true := by decide +kernel

theorem Order_92107_K3 : decide (Order design m_92107_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_92107_K3 : decide (SilenceBefore design m_92107_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_92107_K3 : decide (SilenceAfter design m_92107_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_92107_K3 : decide (FiringBefore design m_92107_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_92107_K3 : decide (FiringAfter design m_92107_K3 k_K3) = true := by decide +kernel
theorem Timing_92107_K3 : decide (Timing design m_92107_K3 timing) = true := by decide +kernel

theorem premises_92107_K3 : Premises design m_92107_K3 k_K3 timing := check_sound check_92107_K3

theorem inverterRead_92107_K3 : InverterRead timing (absentRead m_92107_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_92107_K3

theorem StateBound_92107 : decide (StateBound design (877551 / 1000000 : Rat) (305049 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
