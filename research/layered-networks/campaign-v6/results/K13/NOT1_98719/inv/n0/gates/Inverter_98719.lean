import InverterInstanceTiming

/-! The kernel gate of inverter instance 98719 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_98719_K0 : Measures := ⟨(3003 / 6250 : Rat), (12219 / 25000 : Rat), (24231 / 50000 : Rat), (207 / 50000 : Rat), (83 / 500000 : Rat), (20429 / 500000 : Rat), (487 / 250000 : Rat), (12059 / 500000 : Rat), (7927 / 500000 : Rat), (193103 / 200000 : Rat), (249 / 250000 : Rat), (997 / 1000000 : Rat), (255631 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_98719_K3 : Measures := ⟨(3003 / 6250 : Rat), (12219 / 25000 : Rat), (24231 / 50000 : Rat), (207 / 50000 : Rat), (83 / 500000 : Rat), (20429 / 500000 : Rat), (487 / 250000 : Rat), (12059 / 500000 : Rat), (7927 / 500000 : Rat), (193103 / 200000 : Rat), (249 / 250000 : Rat), (997 / 1000000 : Rat), (255631 / 500000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_98719_K0 : check design m_98719_K0 k_K0 timing = true := by decide +kernel

theorem Order_98719_K0 : decide (Order design m_98719_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_98719_K0 : decide (SilenceBefore design m_98719_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_98719_K0 : decide (SilenceAfter design m_98719_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_98719_K0 : decide (FiringBefore design m_98719_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_98719_K0 : decide (FiringAfter design m_98719_K0 k_K0) = true := by decide +kernel
theorem Timing_98719_K0 : decide (Timing design m_98719_K0 timing) = true := by decide +kernel

theorem premises_98719_K0 : Premises design m_98719_K0 k_K0 timing := check_sound check_98719_K0

theorem inverterRead_98719_K0 : InverterRead timing (absentRead m_98719_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98719_K0

theorem check_98719_K3 : check design m_98719_K3 k_K3 timing = true := by decide +kernel

theorem Order_98719_K3 : decide (Order design m_98719_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_98719_K3 : decide (SilenceBefore design m_98719_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_98719_K3 : decide (SilenceAfter design m_98719_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_98719_K3 : decide (FiringBefore design m_98719_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_98719_K3 : decide (FiringAfter design m_98719_K3 k_K3) = true := by decide +kernel
theorem Timing_98719_K3 : decide (Timing design m_98719_K3 timing) = true := by decide +kernel

theorem premises_98719_K3 : Premises design m_98719_K3 k_K3 timing := check_sound check_98719_K3

theorem inverterRead_98719_K3 : InverterRead timing (absentRead m_98719_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_98719_K3

theorem StateBound_98719 : decide (StateBound design (884933 / 1000000 : Rat) (1221381 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
