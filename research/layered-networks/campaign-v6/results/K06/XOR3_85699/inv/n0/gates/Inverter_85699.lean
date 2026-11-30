import InverterInstanceTiming

/-! The kernel gate of inverter instance 85699 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_85699_K0 : Measures := ⟨(9619 / 20000 : Rat), (391 / 800 : Rat), (9697 / 20000 : Rat), (39 / 10000 : Rat), (2 / 15625 : Rat), (32687 / 500000 : Rat), (707 / 250000 : Rat), (28519 / 1000000 : Rat), (32101 / 1000000 : Rat), (955153 / 1000000 : Rat), (1029 / 1000000 : Rat), (103 / 100000 : Rat), (259363 / 500000 : Rat), (89 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_85699_K3 : Measures := ⟨(9619 / 20000 : Rat), (391 / 800 : Rat), (9697 / 20000 : Rat), (39 / 10000 : Rat), (2 / 15625 : Rat), (32687 / 500000 : Rat), (707 / 250000 : Rat), (28519 / 1000000 : Rat), (32101 / 1000000 : Rat), (955153 / 1000000 : Rat), (1029 / 1000000 : Rat), (103 / 100000 : Rat), (259363 / 500000 : Rat), (177 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_85699_K0 : check design m_85699_K0 k_K0 timing = true := by decide +kernel

theorem Order_85699_K0 : decide (Order design m_85699_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_85699_K0 : decide (SilenceBefore design m_85699_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_85699_K0 : decide (SilenceAfter design m_85699_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_85699_K0 : decide (FiringBefore design m_85699_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_85699_K0 : decide (FiringAfter design m_85699_K0 k_K0) = true := by decide +kernel
theorem Timing_85699_K0 : decide (Timing design m_85699_K0 timing) = true := by decide +kernel

theorem premises_85699_K0 : Premises design m_85699_K0 k_K0 timing := check_sound check_85699_K0

theorem inverterRead_85699_K0 : InverterRead timing (absentRead m_85699_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_85699_K0

theorem check_85699_K3 : check design m_85699_K3 k_K3 timing = true := by decide +kernel

theorem Order_85699_K3 : decide (Order design m_85699_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_85699_K3 : decide (SilenceBefore design m_85699_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_85699_K3 : decide (SilenceAfter design m_85699_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_85699_K3 : decide (FiringBefore design m_85699_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_85699_K3 : decide (FiringAfter design m_85699_K3 k_K3) = true := by decide +kernel
theorem Timing_85699_K3 : decide (Timing design m_85699_K3 timing) = true := by decide +kernel

theorem premises_85699_K3 : Premises design m_85699_K3 k_K3 timing := check_sound check_85699_K3

theorem inverterRead_85699_K3 : InverterRead timing (absentRead m_85699_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_85699_K3

theorem StateBound_85699 : decide (StateBound design (35019 / 40000 : Rat) (1247359 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
