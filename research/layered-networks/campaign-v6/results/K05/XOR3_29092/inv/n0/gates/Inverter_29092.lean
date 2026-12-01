import InverterInstanceTiming

/-! The kernel gate of inverter instance 29092 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_29092_K0 : Measures := ⟨(4807 / 10000 : Rat), (48877 / 100000 : Rat), (96947 / 200000 : Rat), (807 / 200000 : Rat), (81 / 500000 : Rat), (5737 / 125000 : Rat), (609 / 250000 : Rat), (4349 / 500000 : Rat), (907 / 500000 : Rat), (94401 / 100000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (513807 / 1000000 : Rat), (39 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_29092_K3 : Measures := ⟨(4807 / 10000 : Rat), (48877 / 100000 : Rat), (96947 / 200000 : Rat), (807 / 200000 : Rat), (81 / 500000 : Rat), (5737 / 125000 : Rat), (609 / 250000 : Rat), (4349 / 500000 : Rat), (907 / 500000 : Rat), (94401 / 100000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (513807 / 1000000 : Rat), (193 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_29092_K0 : check design m_29092_K0 k_K0 timing = true := by decide +kernel

theorem Order_29092_K0 : decide (Order design m_29092_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_29092_K0 : decide (SilenceBefore design m_29092_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_29092_K0 : decide (SilenceAfter design m_29092_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_29092_K0 : decide (FiringBefore design m_29092_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_29092_K0 : decide (FiringAfter design m_29092_K0 k_K0) = true := by decide +kernel
theorem Timing_29092_K0 : decide (Timing design m_29092_K0 timing) = true := by decide +kernel

theorem premises_29092_K0 : Premises design m_29092_K0 k_K0 timing := check_sound check_29092_K0

theorem inverterRead_29092_K0 : InverterRead timing (absentRead m_29092_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_29092_K0

theorem check_29092_K3 : check design m_29092_K3 k_K3 timing = true := by decide +kernel

theorem Order_29092_K3 : decide (Order design m_29092_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_29092_K3 : decide (SilenceBefore design m_29092_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_29092_K3 : decide (SilenceAfter design m_29092_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_29092_K3 : decide (FiringBefore design m_29092_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_29092_K3 : decide (FiringAfter design m_29092_K3 k_K3) = true := by decide +kernel
theorem Timing_29092_K3 : decide (Timing design m_29092_K3 timing) = true := by decide +kernel

theorem premises_29092_K3 : Premises design m_29092_K3 k_K3 timing := check_sound check_29092_K3

theorem inverterRead_29092_K3 : InverterRead timing (absentRead m_29092_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_29092_K3

theorem StateBound_29092 : decide (StateBound design (173073 / 200000 : Rat) (4909 / 4000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
