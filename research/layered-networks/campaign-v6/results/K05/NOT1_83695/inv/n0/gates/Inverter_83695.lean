import InverterInstanceTiming

/-! The kernel gate of inverter instance 83695 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_83695_K0 : Measures := ⟨(48081 / 100000 : Rat), (48877 / 100000 : Rat), (48479 / 100000 : Rat), (199 / 50000 : Rat), (147 / 1000000 : Rat), (4509 / 125000 : Rat), (1503 / 250000 : Rat), (9159 / 1000000 : Rat), (2481 / 500000 : Rat), (988271 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (516851 / 1000000 : Rat), (49 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_83695_K3 : Measures := ⟨(48081 / 100000 : Rat), (48877 / 100000 : Rat), (48479 / 100000 : Rat), (199 / 50000 : Rat), (147 / 1000000 : Rat), (4509 / 125000 : Rat), (1503 / 250000 : Rat), (9159 / 1000000 : Rat), (2481 / 500000 : Rat), (988271 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (516851 / 1000000 : Rat), (39 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_83695_K0 : check design m_83695_K0 k_K0 timing = true := by decide +kernel

theorem Order_83695_K0 : decide (Order design m_83695_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_83695_K0 : decide (SilenceBefore design m_83695_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_83695_K0 : decide (SilenceAfter design m_83695_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_83695_K0 : decide (FiringBefore design m_83695_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_83695_K0 : decide (FiringAfter design m_83695_K0 k_K0) = true := by decide +kernel
theorem Timing_83695_K0 : decide (Timing design m_83695_K0 timing) = true := by decide +kernel

theorem premises_83695_K0 : Premises design m_83695_K0 k_K0 timing := check_sound check_83695_K0

theorem inverterRead_83695_K0 : InverterRead timing (absentRead m_83695_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_83695_K0

theorem check_83695_K3 : check design m_83695_K3 k_K3 timing = true := by decide +kernel

theorem Order_83695_K3 : decide (Order design m_83695_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_83695_K3 : decide (SilenceBefore design m_83695_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_83695_K3 : decide (SilenceAfter design m_83695_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_83695_K3 : decide (FiringBefore design m_83695_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_83695_K3 : decide (FiringAfter design m_83695_K3 k_K3) = true := by decide +kernel
theorem Timing_83695_K3 : decide (Timing design m_83695_K3 timing) = true := by decide +kernel

theorem premises_83695_K3 : Premises design m_83695_K3 k_K3 timing := check_sound check_83695_K3

theorem inverterRead_83695_K3 : InverterRead timing (absentRead m_83695_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_83695_K3

theorem StateBound_83695 : decide (StateBound design (905591 / 1000000 : Rat) (122011 / 100000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
