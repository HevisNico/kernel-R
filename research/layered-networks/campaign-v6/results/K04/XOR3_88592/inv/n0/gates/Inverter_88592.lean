import InverterInstanceTiming

/-! The kernel gate of inverter instance 88592 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_88592_K0 : Measures := ⟨(48073 / 100000 : Rat), (6109 / 12500 : Rat), (19389 / 40000 : Rat), (799 / 200000 : Rat), (163 / 1000000 : Rat), (999 / 20000 : Rat), (1423 / 200000 : Rat), (2397 / 100000 : Rat), (3507 / 500000 : Rat), (120703 / 125000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (255943 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_88592_K3 : Measures := ⟨(48073 / 100000 : Rat), (6109 / 12500 : Rat), (19389 / 40000 : Rat), (799 / 200000 : Rat), (163 / 1000000 : Rat), (999 / 20000 : Rat), (1423 / 200000 : Rat), (2397 / 100000 : Rat), (3507 / 500000 : Rat), (120703 / 125000 : Rat), (1009 / 1000000 : Rat), (101 / 100000 : Rat), (255943 / 500000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_88592_K0 : check design m_88592_K0 k_K0 timing = true := by decide +kernel

theorem Order_88592_K0 : decide (Order design m_88592_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_88592_K0 : decide (SilenceBefore design m_88592_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_88592_K0 : decide (SilenceAfter design m_88592_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_88592_K0 : decide (FiringBefore design m_88592_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_88592_K0 : decide (FiringAfter design m_88592_K0 k_K0) = true := by decide +kernel
theorem Timing_88592_K0 : decide (Timing design m_88592_K0 timing) = true := by decide +kernel

theorem premises_88592_K0 : Premises design m_88592_K0 k_K0 timing := check_sound check_88592_K0

theorem inverterRead_88592_K0 : InverterRead timing (absentRead m_88592_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_88592_K0

theorem check_88592_K3 : check design m_88592_K3 k_K3 timing = true := by decide +kernel

theorem Order_88592_K3 : decide (Order design m_88592_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_88592_K3 : decide (SilenceBefore design m_88592_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_88592_K3 : decide (SilenceAfter design m_88592_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_88592_K3 : decide (FiringBefore design m_88592_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_88592_K3 : decide (FiringAfter design m_88592_K3 k_K3) = true := by decide +kernel
theorem Timing_88592_K3 : decide (Timing design m_88592_K3 timing) = true := by decide +kernel

theorem premises_88592_K3 : Premises design m_88592_K3 k_K3 timing := check_sound check_88592_K3

theorem inverterRead_88592_K3 : InverterRead timing (absentRead m_88592_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_88592_K3

theorem StateBound_88592 : decide (StateBound design (177019 / 200000 : Rat) (1230383 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
