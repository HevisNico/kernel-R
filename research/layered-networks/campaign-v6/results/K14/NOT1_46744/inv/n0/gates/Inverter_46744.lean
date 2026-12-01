import InverterInstanceTiming

/-! The kernel gate of inverter instance 46744 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_46744_K0 : Measures := ⟨(24031 / 50000 : Rat), (48873 / 100000 : Rat), (19387 / 40000 : Rat), (811 / 200000 : Rat), (159 / 1000000 : Rat), (51163 / 1000000 : Rat), (1161 / 250000 : Rat), (369 / 40000 : Rat), (4859 / 250000 : Rat), (189617 / 200000 : Rat), (503 / 500000 : Rat), (1007 / 1000000 : Rat), (101877 / 200000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_46744_K3 : Measures := ⟨(24031 / 50000 : Rat), (48873 / 100000 : Rat), (19387 / 40000 : Rat), (811 / 200000 : Rat), (159 / 1000000 : Rat), (51163 / 1000000 : Rat), (1161 / 250000 : Rat), (369 / 40000 : Rat), (4859 / 250000 : Rat), (189617 / 200000 : Rat), (503 / 500000 : Rat), (1007 / 1000000 : Rat), (101877 / 200000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_46744_K0 : check design m_46744_K0 k_K0 timing = true := by decide +kernel

theorem Order_46744_K0 : decide (Order design m_46744_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_46744_K0 : decide (SilenceBefore design m_46744_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_46744_K0 : decide (SilenceAfter design m_46744_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_46744_K0 : decide (FiringBefore design m_46744_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_46744_K0 : decide (FiringAfter design m_46744_K0 k_K0) = true := by decide +kernel
theorem Timing_46744_K0 : decide (Timing design m_46744_K0 timing) = true := by decide +kernel

theorem premises_46744_K0 : Premises design m_46744_K0 k_K0 timing := check_sound check_46744_K0

theorem inverterRead_46744_K0 : InverterRead timing (absentRead m_46744_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46744_K0

theorem check_46744_K3 : check design m_46744_K3 k_K3 timing = true := by decide +kernel

theorem Order_46744_K3 : decide (Order design m_46744_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_46744_K3 : decide (SilenceBefore design m_46744_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_46744_K3 : decide (SilenceAfter design m_46744_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_46744_K3 : decide (FiringBefore design m_46744_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_46744_K3 : decide (FiringAfter design m_46744_K3 k_K3) = true := by decide +kernel
theorem Timing_46744_K3 : decide (Timing design m_46744_K3 timing) = true := by decide +kernel

theorem premises_46744_K3 : Premises design m_46744_K3 k_K3 timing := check_sound check_46744_K3

theorem inverterRead_46744_K3 : InverterRead timing (absentRead m_46744_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46744_K3

theorem StateBound_46744 : decide (StateBound design (869151 / 1000000 : Rat) (49067 / 40000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
