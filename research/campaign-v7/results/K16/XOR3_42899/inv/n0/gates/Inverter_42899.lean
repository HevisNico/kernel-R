import InverterInstanceTiming

/-! The kernel gate of inverter instance 42899 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_42899_K0 : Measures := ⟨(48007 / 100000 : Rat), (48877 / 100000 : Rat), (24221 / 50000 : Rat), (87 / 20000 : Rat), (141 / 1000000 : Rat), (2853 / 62500 : Rat), (361 / 125000 : Rat), (10903 / 1000000 : Rat), (10211 / 500000 : Rat), (118121 / 125000 : Rat), (199 / 200000 : Rat), (249 / 250000 : Rat), (256467 / 500000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_42899_K3 : Measures := ⟨(48007 / 100000 : Rat), (48877 / 100000 : Rat), (24221 / 50000 : Rat), (87 / 20000 : Rat), (141 / 1000000 : Rat), (2853 / 62500 : Rat), (361 / 125000 : Rat), (10903 / 1000000 : Rat), (10211 / 500000 : Rat), (118121 / 125000 : Rat), (199 / 200000 : Rat), (249 / 250000 : Rat), (256467 / 500000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_42899_K0 : check design m_42899_K0 k_K0 timing = true := by decide +kernel

theorem Order_42899_K0 : decide (Order design m_42899_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_42899_K0 : decide (SilenceBefore design m_42899_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_42899_K0 : decide (SilenceAfter design m_42899_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_42899_K0 : decide (FiringBefore design m_42899_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_42899_K0 : decide (FiringAfter design m_42899_K0 k_K0) = true := by decide +kernel
theorem Timing_42899_K0 : decide (Timing design m_42899_K0 timing) = true := by decide +kernel

theorem premises_42899_K0 : Premises design m_42899_K0 k_K0 timing := check_sound check_42899_K0

theorem inverterRead_42899_K0 : InverterRead timing (absentRead m_42899_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_42899_K0

theorem check_42899_K3 : check design m_42899_K3 k_K3 timing = true := by decide +kernel

theorem Order_42899_K3 : decide (Order design m_42899_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_42899_K3 : decide (SilenceBefore design m_42899_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_42899_K3 : decide (SilenceAfter design m_42899_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_42899_K3 : decide (FiringBefore design m_42899_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_42899_K3 : decide (FiringAfter design m_42899_K3 k_K3) = true := by decide +kernel
theorem Timing_42899_K3 : decide (Timing design m_42899_K3 timing) = true := by decide +kernel

theorem premises_42899_K3 : Premises design m_42899_K3 k_K3 timing := check_sound check_42899_K3

theorem inverterRead_42899_K3 : InverterRead timing (absentRead m_42899_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_42899_K3

theorem StateBound_42899 : decide (StateBound design (86621 / 100000 : Rat) (24113 / 20000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
