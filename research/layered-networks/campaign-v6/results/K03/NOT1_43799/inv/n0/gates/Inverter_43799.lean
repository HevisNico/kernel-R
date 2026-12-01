import InverterInstanceTiming

/-! The kernel gate of inverter instance 43799 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_43799_K0 : Measures := ⟨(24047 / 50000 : Rat), (48879 / 100000 : Rat), (96973 / 200000 : Rat), (157 / 40000 : Rat), (41 / 250000 : Rat), (66301 / 1000000 : Rat), (4461 / 1000000 : Rat), (2703 / 200000 : Rat), (14107 / 1000000 : Rat), (92497 / 100000 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (257287 / 500000 : Rat), (93 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_43799_K3 : Measures := ⟨(24047 / 50000 : Rat), (48879 / 100000 : Rat), (96973 / 200000 : Rat), (157 / 40000 : Rat), (41 / 250000 : Rat), (66301 / 1000000 : Rat), (4461 / 1000000 : Rat), (2703 / 200000 : Rat), (14107 / 1000000 : Rat), (92497 / 100000 : Rat), (1023 / 1000000 : Rat), (16 / 15625 : Rat), (257287 / 500000 : Rat), (23 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_43799_K0 : check design m_43799_K0 k_K0 timing = true := by decide +kernel

theorem Order_43799_K0 : decide (Order design m_43799_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_43799_K0 : decide (SilenceBefore design m_43799_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_43799_K0 : decide (SilenceAfter design m_43799_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_43799_K0 : decide (FiringBefore design m_43799_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_43799_K0 : decide (FiringAfter design m_43799_K0 k_K0) = true := by decide +kernel
theorem Timing_43799_K0 : decide (Timing design m_43799_K0 timing) = true := by decide +kernel

theorem premises_43799_K0 : Premises design m_43799_K0 k_K0 timing := check_sound check_43799_K0

theorem inverterRead_43799_K0 : InverterRead timing (absentRead m_43799_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_43799_K0

theorem check_43799_K3 : check design m_43799_K3 k_K3 timing = true := by decide +kernel

theorem Order_43799_K3 : decide (Order design m_43799_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_43799_K3 : decide (SilenceBefore design m_43799_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_43799_K3 : decide (SilenceAfter design m_43799_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_43799_K3 : decide (FiringBefore design m_43799_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_43799_K3 : decide (FiringAfter design m_43799_K3 k_K3) = true := by decide +kernel
theorem Timing_43799_K3 : decide (Timing design m_43799_K3 timing) = true := by decide +kernel

theorem premises_43799_K3 : Premises design m_43799_K3 k_K3 timing := check_sound check_43799_K3

theorem inverterRead_43799_K3 : InverterRead timing (absentRead m_43799_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_43799_K3

theorem StateBound_43799 : decide (StateBound design (84789 / 100000 : Rat) (622683 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
