import InverterInstanceTiming

/-! The kernel gate of inverter instance 33202 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_33202_K0 : Measures := ⟨(9609 / 20000 : Rat), (12219 / 25000 : Rat), (96921 / 200000 : Rat), (831 / 200000 : Rat), (143 / 1000000 : Rat), (49807 / 1000000 : Rat), (1709 / 1000000 : Rat), (17359 / 1000000 : Rat), (16721 / 1000000 : Rat), (960137 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (257703 / 500000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_33202_K3 : Measures := ⟨(9609 / 20000 : Rat), (12219 / 25000 : Rat), (96921 / 200000 : Rat), (831 / 200000 : Rat), (143 / 1000000 : Rat), (49807 / 1000000 : Rat), (1709 / 1000000 : Rat), (17359 / 1000000 : Rat), (16721 / 1000000 : Rat), (960137 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (257703 / 500000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_33202_K0 : check design m_33202_K0 k_K0 timing = true := by decide +kernel

theorem Order_33202_K0 : decide (Order design m_33202_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_33202_K0 : decide (SilenceBefore design m_33202_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_33202_K0 : decide (SilenceAfter design m_33202_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_33202_K0 : decide (FiringBefore design m_33202_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_33202_K0 : decide (FiringAfter design m_33202_K0 k_K0) = true := by decide +kernel
theorem Timing_33202_K0 : decide (Timing design m_33202_K0 timing) = true := by decide +kernel

theorem premises_33202_K0 : Premises design m_33202_K0 k_K0 timing := check_sound check_33202_K0

theorem inverterRead_33202_K0 : InverterRead timing (absentRead m_33202_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33202_K0

theorem check_33202_K3 : check design m_33202_K3 k_K3 timing = true := by decide +kernel

theorem Order_33202_K3 : decide (Order design m_33202_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_33202_K3 : decide (SilenceBefore design m_33202_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_33202_K3 : decide (SilenceAfter design m_33202_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_33202_K3 : decide (FiringBefore design m_33202_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_33202_K3 : decide (FiringAfter design m_33202_K3 k_K3) = true := by decide +kernel
theorem Timing_33202_K3 : decide (Timing design m_33202_K3 timing) = true := by decide +kernel

theorem premises_33202_K3 : Premises design m_33202_K3 k_K3 timing := check_sound check_33202_K3

theorem inverterRead_33202_K3 : InverterRead timing (absentRead m_33202_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33202_K3

theorem StateBound_33202 : decide (StateBound design (880061 / 1000000 : Rat) (1197813 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
