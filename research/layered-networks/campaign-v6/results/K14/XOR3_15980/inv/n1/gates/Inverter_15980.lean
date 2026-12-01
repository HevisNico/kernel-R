import InverterInstanceTiming

/-! The kernel gate of inverter instance 15980 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_15980_K0 : Measures := ⟨(6009 / 12500 : Rat), (48879 / 100000 : Rat), (96951 / 200000 : Rat), (807 / 200000 : Rat), (77 / 500000 : Rat), (34217 / 1000000 : Rat), (1801 / 250000 : Rat), (8761 / 500000 : Rat), (361 / 125000 : Rat), (184691 / 200000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (20639 / 40000 : Rat), (39 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_15980_K3 : Measures := ⟨(6009 / 12500 : Rat), (48879 / 100000 : Rat), (96951 / 200000 : Rat), (807 / 200000 : Rat), (77 / 500000 : Rat), (34217 / 1000000 : Rat), (1801 / 250000 : Rat), (8761 / 500000 : Rat), (361 / 125000 : Rat), (184691 / 200000 : Rat), (41 / 40000 : Rat), (513 / 500000 : Rat), (20639 / 40000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_15980_K0 : check design m_15980_K0 k_K0 timing = true := by decide +kernel

theorem Order_15980_K0 : decide (Order design m_15980_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_15980_K0 : decide (SilenceBefore design m_15980_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_15980_K0 : decide (SilenceAfter design m_15980_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_15980_K0 : decide (FiringBefore design m_15980_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_15980_K0 : decide (FiringAfter design m_15980_K0 k_K0) = true := by decide +kernel
theorem Timing_15980_K0 : decide (Timing design m_15980_K0 timing) = true := by decide +kernel

theorem premises_15980_K0 : Premises design m_15980_K0 k_K0 timing := check_sound check_15980_K0

theorem inverterRead_15980_K0 : InverterRead timing (absentRead m_15980_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_15980_K0

theorem check_15980_K3 : check design m_15980_K3 k_K3 timing = true := by decide +kernel

theorem Order_15980_K3 : decide (Order design m_15980_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_15980_K3 : decide (SilenceBefore design m_15980_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_15980_K3 : decide (SilenceAfter design m_15980_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_15980_K3 : decide (FiringBefore design m_15980_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_15980_K3 : decide (FiringAfter design m_15980_K3 k_K3) = true := by decide +kernel
theorem Timing_15980_K3 : decide (Timing design m_15980_K3 timing) = true := by decide +kernel

theorem premises_15980_K3 : Premises design m_15980_K3 k_K3 timing := check_sound check_15980_K3

theorem inverterRead_15980_K3 : InverterRead timing (absentRead m_15980_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_15980_K3

theorem StateBound_15980 : decide (StateBound design (846401 / 1000000 : Rat) (1222153 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
