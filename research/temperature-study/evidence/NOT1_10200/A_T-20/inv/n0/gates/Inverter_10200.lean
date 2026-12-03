import InverterInstanceTiming

/-! The kernel gate of inverter instance 10200 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_10200_K0 : Measures := ⟨(11943 / 25000 : Rat), (48771 / 100000 : Rat), (96543 / 200000 : Rat), (999 / 200000 : Rat), (107 / 1000000 : Rat), (21943 / 500000 : Rat), (3991 / 1000000 : Rat), (3253 / 200000 : Rat), (8921 / 500000 : Rat), (467987 / 500000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (513381 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_10200_K3 : Measures := ⟨(11943 / 25000 : Rat), (48771 / 100000 : Rat), (96543 / 200000 : Rat), (999 / 200000 : Rat), (107 / 1000000 : Rat), (21943 / 500000 : Rat), (3991 / 1000000 : Rat), (3253 / 200000 : Rat), (8921 / 500000 : Rat), (467987 / 500000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (513381 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_10200_K0 : check design m_10200_K0 k_K0 timing = true := by decide +kernel

theorem Order_10200_K0 : decide (Order design m_10200_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_10200_K0 : decide (SilenceBefore design m_10200_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_10200_K0 : decide (SilenceAfter design m_10200_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_10200_K0 : decide (FiringBefore design m_10200_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_10200_K0 : decide (FiringAfter design m_10200_K0 k_K0) = true := by decide +kernel
theorem Timing_10200_K0 : decide (Timing design m_10200_K0 timing) = true := by decide +kernel

theorem premises_10200_K0 : Premises design m_10200_K0 k_K0 timing := check_sound check_10200_K0

theorem inverterRead_10200_K0 : InverterRead timing (absentRead m_10200_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_10200_K0

theorem check_10200_K3 : check design m_10200_K3 k_K3 timing = true := by decide +kernel

theorem Order_10200_K3 : decide (Order design m_10200_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_10200_K3 : decide (SilenceBefore design m_10200_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_10200_K3 : decide (SilenceAfter design m_10200_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_10200_K3 : decide (FiringBefore design m_10200_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_10200_K3 : decide (FiringAfter design m_10200_K3 k_K3) = true := by decide +kernel
theorem Timing_10200_K3 : decide (Timing design m_10200_K3 timing) = true := by decide +kernel

theorem premises_10200_K3 : Premises design m_10200_K3 k_K3 timing := check_sound check_10200_K3

theorem inverterRead_10200_K3 : InverterRead timing (absentRead m_10200_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_10200_K3

theorem StateBound_10200 : decide (StateBound design (214959 / 250000 : Rat) (301977 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
