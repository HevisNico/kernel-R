import InverterInstanceTiming

/-! The kernel gate of inverter instance 46792 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_46792_K0 : Measures := ⟨(480929 / 1000000 : Rat), (48877 / 100000 : Rat), (969699 / 2000000 : Rat), (7841 / 2000000 : Rat), (33 / 200000 : Rat), (59511 / 1000000 : Rat), (1749 / 500000 : Rat), (2527 / 250000 : Rat), (21819 / 1000000 : Rat), (470229 / 500000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (103357 / 200000 : Rat), (93 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_46792_K3 : Measures := ⟨(480929 / 1000000 : Rat), (48877 / 100000 : Rat), (969699 / 2000000 : Rat), (7841 / 2000000 : Rat), (33 / 200000 : Rat), (59511 / 1000000 : Rat), (1749 / 500000 : Rat), (2527 / 250000 : Rat), (21819 / 1000000 : Rat), (470229 / 500000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (103357 / 200000 : Rat), (37 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_46792_K0 : check design m_46792_K0 k_K0 timing = true := by decide +kernel

theorem Order_46792_K0 : decide (Order design m_46792_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_46792_K0 : decide (SilenceBefore design m_46792_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_46792_K0 : decide (SilenceAfter design m_46792_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_46792_K0 : decide (FiringBefore design m_46792_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_46792_K0 : decide (FiringAfter design m_46792_K0 k_K0) = true := by decide +kernel
theorem Timing_46792_K0 : decide (Timing design m_46792_K0 timing) = true := by decide +kernel

theorem premises_46792_K0 : Premises design m_46792_K0 k_K0 timing := check_sound check_46792_K0

theorem inverterRead_46792_K0 : InverterRead timing (absentRead m_46792_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46792_K0

theorem check_46792_K3 : check design m_46792_K3 k_K3 timing = true := by decide +kernel

theorem Order_46792_K3 : decide (Order design m_46792_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_46792_K3 : decide (SilenceBefore design m_46792_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_46792_K3 : decide (SilenceAfter design m_46792_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_46792_K3 : decide (FiringBefore design m_46792_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_46792_K3 : decide (FiringAfter design m_46792_K3 k_K3) = true := by decide +kernel
theorem Timing_46792_K3 : decide (Timing design m_46792_K3 timing) = true := by decide +kernel

theorem premises_46792_K3 : Premises design m_46792_K3 k_K3 timing := check_sound check_46792_K3

theorem inverterRead_46792_K3 : InverterRead timing (absentRead m_46792_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46792_K3

theorem StateBound_46792 : decide (StateBound design (862079 / 1000000 : Rat) (248771 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances
